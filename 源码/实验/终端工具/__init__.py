'登记六种面向模型的持久终端工具，所有者是发起它们的智能体。后台 id 由任务层收集，发送开始前先记下那一次操作'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy import functools,queue,threading
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 是否整值数,utf8字节数
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...终端.终端 import 终端会话标识工具,搭建请求,发送请求,读取请求
lazy from ...内核.工具 import 工具参数错误,线上键
lazy from .渲染 import 终端渲染工具,截断标记
lazy from . import (
    渲染,
    后台,
    异常,
)
lazy from .异常 import 终端工具错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['终端工具插件','终端工具配置']


@数据类(frozen=True)
class 终端工具部署:
    '校验后的终端工具部署设置'
    后台启用:bool
    结果字节:int


默认结果字节=256*1024
最小结果字节=64#截断回执里要保住计数器签发的 PTY 与任务 id


class 终端工具配置(BaseModel):
    '终端工具的部署开关与结果上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    允许后台运行:bool=Field(True,alias='enableRunInBackground',description='是否允许命令转后台')
    结果字节:int=Field(默认结果字节,alias='maxResultBytes',ge=最小结果字节,description='一次工具结果最多带多少字节')


@数据类(frozen=True)
class 关闭结果:
    'terminal_close 的输出'
    会话标识:str
    结局:Literal['closed','already-closing']

    def 转字典(自身)->dict:
        '写成线协议值'
        return {'sessionId':自身.会话标识,'outcome':自身.结局}


class 终端调用工具:
    '终端工具发起智能体、会话标识与结果文本块'
    @staticmethod
    def 要求智能体(智能体:object)->object:
        '终端工具要求发起智能体'
        if 智能体 is None:
            raise 终端工具错误('terminal tools require an initiating agent')
        return 智能体

    @staticmethod
    def 打上会话标识(会话标识值:str)->object:
        '把参数里的 sessionId 打成 TerminalSessionId'
        if not isinstance(会话标识值,str) or len(会话标识值)==0:
            raise 工具参数错误(['sessionId 必须是非空字符串'])
        return 终端会话标识工具.终端会话标识(会话标识值)

    @staticmethod
    def 读取原文单文本(内容:object)->str|None:
        '从权威 JSON 块数组读取唯一文本块正文'
        if 内容 is None or len(内容)!=1:
            return None
        文本块=内容[0]
        if 文本块['type']=='text':
            return 文本块['text']
        return None


偏应用=functools.partial


class 终端工具插件:
    '登记全部终端工具与最少用法说明'
    依赖=['terminals','tools','systemPrompt']
    Config=终端工具配置

    def __init__(自身,上下文:上下文,配置值:终端工具配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记六种终端工具，并写入最少用法'
        上下文=自身.上下文
        部署=终端工具部署(自身.配置值.允许后台运行,自身.配置值.结果字节)
        后台启用=部署.后台启用
        结果字节=部署.结果字节

        def 收口内容(_执行:object,结果:dict)->list|None:
            '执行后封顶文本内容'
            原文=终端调用工具.读取原文单文本(结果['content'] if 'content' in 结果 else None)
            if 原文 is None:
                return None
            if utf8字节数(原文)<=结果字节:
                封顶=原文
            else:
                标记字节=utf8字节数(截断标记)
                if 标记字节>=结果字节:
                    封顶=终端渲染工具.保留文本(截断标记,结果字节,'tail')
                else:
                    封顶=终端渲染工具.保留文本(原文,结果字节-标记字节,'head')+截断标记
            return [{'type':'text','text':封顶}]

        上下文.systemPrompt.段落(
            'tool:pty',
            上下文.systemPrompt.获取段落顺序('TOOL_PTY'),
            'Use a terminal session only when work needs persistent terminal state or interactive stdin; prefer shell/read/write/edit for bounded one-shot operations. Track every terminal session id and close sessions that no longer matter. An inferred_idle or timeout result does not prove the foreground command exited.',
        )

        # 打开持久会话，结果按字节上限封顶
        def 呈现打开(类型:str,名称:str|None)->dict:
            '打开终端的通用卡片'
            标题后缀=名称 if 名称 is not None else 类型
            return {'card':'generic','title':'打开终端 '+str(标题后缀),'kind':'execute'}

        def 渲染打开结果(_参数:object,输出值:dict)->list:
            '渲染打开结果文本块'
            显示名=输出值['name'] if 'name' in 输出值 else None
            会话号=输出值['sessionId']
            标签=会话号 if 显示名 is None else str(会话号)+' ('+str(显示名)+')'
            前缀='started terminal session '+str(标签)+' [type: '+str(输出值['type'])+']\n'
            开机原文=输出值['motd'] if 'motd' in 输出值 else None
            开机=开机原文 if 开机原文 is not None and len(开机原文)>0 else '(no startup output)'
            完整=前缀+开机
            if utf8字节数(完整)<=结果字节:
                文本=完整
            else:
                固定=前缀+截断标记
                固定字节=utf8字节数(固定)
                if 固定字节>=结果字节:
                    文本=终端渲染工具.保留文本(固定,结果字节,'head')
                else:
                    文本=前缀+终端渲染工具.保留文本(开机,结果字节-固定字节,'tail')+截断标记
            return [{'type':'text','text':文本}]

        @上下文.tools.登记(
            名称='pty_open',
            描述='用已登记的后端类型创建持久、按所有者隔离的终端会话。用于必须在多次工具调用之间保留的 shell 或 REPL 状态。',
            渲染=渲染打开结果,
            呈现调用=呈现打开,
            最终化内容=收口内容,
        )
        def 打开终端(
            类型:Annotated[str,线上键('type'),'已登记的终端后端类型，通常是 "shell"。'],
            名称:Annotated[str|None,线上键('name'),'可选的、仅所有者可见的显示名，例如 "main" 或 "gdb"。']=None,
            目录:Annotated[str|None,线上键('cwd'),'初始工作目录。默认是部署的工作区根目录。']=None,
            *,
            执行,
        )->dict:
            '创建持久、所有者隔离的终端会话'
            if not isinstance(类型,str) or len(类型)==0:
                raise 工具参数错误(['type 必须是非空字符串'])
            原始={'type':类型}
            if 名称 is not None:
                原始['name']=名称
            if 目录 is not None:
                原始['cwd']=目录
            请求=搭建请求.从原始(原始)
            return 上下文.terminals.搭建(终端调用工具.要求智能体(执行.智能体),请求).转字典()

        # 发送：前台等到结算，或立刻返回后台任务
        def 渲染发送结果(_参数:object,输出值:dict)->list:
            '后台报任务 id，前台渲染视口'
            if 输出值['kind']=='background':
                文本='started background job '+str(输出值['jobId'])
            else:
                视口原文=输出值['viewport'] if 'viewport' in 输出值 else None
                视口=视口原文 if 视口原文 is not None and len(视口原文)>0 else '(no new output)'
                会话状态=输出值['sessionStatus']
                if 会话状态['kind']=='running':
                    状态='running'
                else:
                    退出码=会话状态['exitCode'] if 'exitCode' in 会话状态 else None
                    信号=会话状态['signal'] if 'signal' in 会话状态 else None
                    状态=('exited code='+str(退出码 if 退出码 is not None else 'null')
                        +' signal='+str(信号 if 信号 is not None else 'null'))
                文本=终端渲染工具.正文加后缀封顶(
                    视口,
                    '\n[wait: '+str(输出值['waitReason'])+']\n[session: '+状态+']',
                    输出值['truncated'] is True,
                    结果字节,
                )
            return [{'type':'text','text':文本}]

        def 发送呈现元(_参数:object,输出值:dict)->dict|None:
            '前台才给元数据；后台为 null'
            if 输出值['kind']!='foreground':
                return None
            return {
                'viewport':输出值['viewport'],
                'waitReason':输出值['waitReason'],
                'sessionStatus':输出值['sessionStatus'],
                'truncated':输出值['truncated'],
            }

        def 呈现发送(会话标识:str,文本:str,提交:bool|None,后台:bool|None)->dict:
            '后台用通用卡，前台用终端卡'
            if 后台 is True:
                return {
                    'card':'generic',
                    'title':'在后台发送到终端 '+str(会话标识),
                    'kind':'execute',
                    'rawInput':文本,
                }
            标题=文本 if 文本 is not None and len(文本)>0 else '(发送输入)'
            return {
                'card':'terminal',
                'title':标题,
                'description':'终端 '+str(会话标识),
            }

        def 呈现发送结果(会话标识:str,文本:str,提交:bool|None,后台:bool|None,结果:dict)->dict|None:
            '后台或错误不渲染；否则终端输出卡'
            if 后台 is True or ('isError' in 结果 and 结果['isError']):
                return None
            原文=终端调用工具.读取原文单文本(结果['content'] if 'content' in 结果 else None)
            if 原文 is None:
                return None
            return {'card':'terminal','output':原文}

        发送描述=('向持久终端发送文本。默认会提交 Enter，并等待提示符、标准输入等待、输出静默、超时或会话退出。'
            +(' 后台模式返回供 job_output 或 job_kill 使用的作业 id。' if 后台启用 else ''))

        @上下文.tools.登记(
            名称='pty_send',
            描述=发送描述,
            渲染=渲染发送结果,
            呈现元数据=发送呈现元,
            呈现调用=呈现发送,
            呈现结果=呈现发送结果,
            最终化内容=收口内容,
        )
        def 发送(
            会话标识:Annotated[str,线上键('sessionId'),'terminal_open 或 terminal_list 返回的终端会话 id。'],
            文本:Annotated[str,线上键('text'),'写到终端的 UTF-8 文本。'],
            提交:Annotated[bool|None,线上键('submit'),'在文本后提交 Enter（默认 true）。控制字符或未完成的 REPL 输入设为 false。']=None,
            后台:Annotated[bool|None,线上键('run_in_background'),'立即返回作业 id；用 job_output 收集，或用 job_kill 停止。']=None,
            *,
            执行,
        )->dict:
            '前台等待结算，或后台立刻返回任务 id'
            # 缺席提交时默认提交回车
            所有者=终端调用工具.要求智能体(执行.智能体)
            标识=终端调用工具.打上会话标识(会话标识)
            收提交=True if 提交 is None else 提交
            请求=发送请求(文本,收提交)
            # 后台先把操作留空，任务层开拉时才能读到这一次发送
            if 后台 is True:
                if not 后台启用:
                    raise 工具参数错误(['background terminal sends are disabled by tool-terminal configuration'])
                任务服务=上下文.获取服务('jobs',False)
                if 任务服务 is None:
                    raise 终端工具错误('background terminal sends require @deepseek-ai/dsh-jobs and @deepseek-ai/dsh-tool-jobs')
                操作=None
                def 获取操作()->object:
                    '发送开始前读到空'
                    return 操作
                def 读取发送(起始字节:int)->dict:
                    '按已交付字节保持游标单调；发送尚未开始则交空'
                    活发送=获取操作()
                    if 活发送 is None:
                        return {'text':'','nextOffset':起始字节,'lossy':False}
                    读取=活发送.读取输出()
                    增量=读取.增量 if 读取.增量 is not None else ''
                    if 增量.endswith('\n') or len(增量)==0:
                        分隔=''
                    else:
                        分隔='\n'
                    if 读取.已截断 is True:
                        文本=增量+分隔+'[output truncated]'
                    else:
                        文本=增量
                    return {'text':文本,'nextOffset':起始字节+utf8字节数(文本),'lossy':False}
                def 任务体()->dict:
                    '在通用任务层下拉起后台终端发送'
                    nonlocal 操作
                    操作=上下文.terminals.开始发送(所有者,标识,请求)
                    结局队列=queue.Queue()#任务层用 get 取结局
                    def 监视发送():
                        '发送结束后把结局放进队列'
                        try:
                            操作.done.wait()
                            if 操作.失败值 is not None:
                                raise 操作.失败值
                            会话状态=操作.结果值.会话状态
                            if 会话状态.种类=='running':
                                详情='wait: '+str(操作.结果值.等待原因)
                            else:
                                退出码=会话状态.退出码
                                信号=会话状态.信号
                                原因=退出码 if 退出码 is not None else (信号 if 信号 is not None else 'unknown')
                                详情='session exited: '+str(原因)
                            结局队列.put({'status':'completed','detail':详情})
                        except Exception as 错误:
                            结局队列.put({'status':'failed','detail':str(错误)})
                    threading.Thread(target=监视发送,daemon=True).start()
                    return {'done':结局队列}
                编号=任务服务.启动({
                    'kind':'pty-send',
                    'label':str(标识)+': '+(文本 if len(文本)>0 else '(input)'),
                    'owner':所有者.id,
                    'outputLimitBytes':结果字节,
                    'output':[{'read':读取发送}],
                    'run':任务体,
                })
                return {'kind':'background','jobId':编号}
            # 前台等到这次发送自己结束
            操作=上下文.terminals.开始发送(所有者,标识,请求)
            操作.done.wait()
            if 操作.失败值 is not None:
                raise 操作.失败值
            结果=操作.结果值.转字典()
            结果['kind']='foreground'
            return 结果

        # 读取一页回滚，不往终端写
        def 渲染读取结果(_参数:object,输出值:dict)->list:
            '渲染读取结果文本块'
            页原文=输出值['text'] if 'text' in 输出值 else None
            页文本=页原文 if 页原文 is not None and len(页原文)>0 else '(no retained output)'
            return [{'type':'text','text':终端渲染工具.正文加后缀封顶(
                页文本,
                '\n[lines: '+str(输出值['lineBegin'])+'-'+str(输出值['lineEnd'])+' of '+str(输出值['totalLines'])+']',
                输出值['truncated'] is True,
                结果字节,
            )}]

        def 呈现读取(会话标识:str)->dict:
            '读取终端的通用卡片'
            return {'card':'generic','title':'读取终端 '+str(会话标识),'kind':'read'}

        @上下文.tools.登记(
            名称='pty_read',
            描述='从持久终端读取一页有界的保留输出，不发送输入。',
            渲染=渲染读取结果,
            呈现调用=呈现读取,
            最终化内容=收口内容,
        )
        def 读取(
            会话标识:Annotated[str,线上键('sessionId'),'终端会话 id。'],
            偏移:Annotated[float|None,线上键('offset'),'相对最新一行的行偏移（默认 0）。']=None,
            count:Annotated[float|None,线上键('count'),'请求的行数（默认 500；后端上限仍然生效）。']=None,
            *,
            执行,
        )->dict:
            '读回滚页，不发送输入'
            收偏移=None
            行数=None
            if 偏移 is not None:
                收偏移=偏移
                if not 是否整值数(收偏移) or 收偏移<0:
                    raise 工具参数错误(['PTY 读取偏移必须是非负整数'])
                收偏移=int(收偏移)
            if count is not None:
                行数=count
                if not 是否整值数(行数) or 行数<=0:
                    raise 工具参数错误(['PTY 读取行数必须是正整数'])
                行数=int(行数)
            return 上下文.terminals.读取回滚(
                终端调用工具.要求智能体(执行.智能体),
                终端调用工具.打上会话标识(会话标识),
                读取请求(收偏移,行数),
            ).转字典()

        # 关闭已拥有的会话，并等到进程树消失
        def 渲染关闭结果(_参数:object,输出值:关闭结果)->list:
            '渲染关闭结果文本块'
            if 输出值.结局=='closed':
                文本='closed terminal session '+str(输出值.会话标识)
            else:
                文本='terminal session '+str(输出值.会话标识)+' was already closing'
            return [{'type':'text','text':文本}]

        def 呈现关闭(会话标识:str)->dict:
            '关闭终端的通用卡片'
            return {'card':'generic','title':'关闭终端 '+str(会话标识),'kind':'delete'}

        @上下文.tools.登记(
            名称='pty_close',
            描述='关闭一个持久终端，并等到它捕获的、由它拥有的进程树消失。',
            渲染=渲染关闭结果,
            呈现调用=呈现关闭,
            最终化内容=收口内容,
        )
        def 关闭(
            会话标识:Annotated[str,线上键('sessionId'),'终端会话 id。'],
            *,
            执行,
        )->关闭结果:
            '关闭一次已拥有会话并等待进程树消失'
            标识=终端调用工具.打上会话标识(会话标识)
            已关闭=上下文.terminals.关闭(终端调用工具.要求智能体(执行.智能体),标识)
            return 关闭结果(标识,'closed' if 已关闭 else 'already-closing')

        # 只列出当前所有者的会话
        def 渲染列表结果(_参数:object,输出值:list)->list:
            '渲染会话列表文本块'
            if 输出值 is None or len(输出值)==0:
                文本='(no terminal sessions)'
            else:
                会话行列表=[]
                for 会话 in 输出值:
                    显示名=会话['name'] if 'name' in 会话 else None
                    名段='' if 显示名 is None else ' ('+str(显示名)+')'
                    进程号=会话['pid'] if 'pid' in 会话 else None
                    进程段='' if 进程号 is None else ' pid='+str(进程号)
                    会话状态=会话['status']
                    if 会话状态['kind']=='running':
                        状态='running'
                    else:
                        退出码=会话状态['exitCode'] if 'exitCode' in 会话状态 else None
                        信号=会话状态['signal'] if 'signal' in 会话状态 else None
                        状态=('exited code='+str(退出码 if 退出码 is not None else 'null')
                            +' signal='+str(信号 if 信号 is not None else 'null'))
                    会话行列表.append(str(会话['sessionId'])+名段+' ['+str(会话['type'])+'] '+状态+进程段)
                文本='\n'.join(会话行列表)
            return [{'type':'text','text':终端渲染工具.正文加后缀封顶(文本,'',False,结果字节)}]

        def 呈现列表()->dict:
            '列出会话的通用卡片'
            return {'card':'generic','title':'列出终端会话','kind':'read'}

        @上下文.tools.登记(
            名称='pty_list',
            描述='列出当前智能体拥有的持久终端会话。',
            渲染=渲染列表结果,
            呈现调用=呈现列表,
            最终化内容=收口内容,
        )
        def 列出(*,执行)->tuple:
            '列出本所有者快照'
            快照列表=上下文.terminals.列出(终端调用工具.要求智能体(执行.智能体))
            return tuple(快照.转字典() for 快照 in 快照列表)

        return 打开终端,发送,读取,关闭,列出


default=终端工具插件
