'登记六种面向模型的持久终端工具，所有者是发起它们的智能体。后台 id 由任务层收集，发送开始前先记下那一次操作'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
import functools,queue,threading
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 是否整值数
from pydantic import BaseModel,ConfigDict,Field
from ...终端.终端 import 终端会话标识,搭建请求,发送请求,读取请求
from ...内核.工具 import 工具参数错误,线上键
from .渲染 import (
    封顶终端文本,
    渲染列表,
    渲染读取,
    渲染发送,
    渲染发送读取,
    渲染打开,
)
from .后台 import 作成发送源
from . import (
    渲染,
    后台,
    异常,
)
from .异常 import 终端工具错误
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


def 要求智能体(智能体:object)->object:
    '终端工具要求发起智能体'
    if 智能体 is None:
        raise 终端工具错误('terminal tools require an initiating agent')
    return 智能体


def 打上会话标识(会话标识值:str)->object:
    '把参数里的 sessionId 打成 TerminalSessionId'
    if not isinstance(会话标识值,str) or len(会话标识值)==0:
        raise 工具参数错误(['sessionId 必须是非空字符串'])
    return 终端会话标识(会话标识值)


def 做成文本结果(文本:str,最大字节:int)->list:
    '封顶后做成单块文本 ContentBlock'
    return [{'type':'text','text':封顶终端文本(文本,最大字节)}]


def 读取原文单文本(内容:object)->str|None:
    '从权威 JSON 块数组读取唯一文本块正文'
    if 内容 is None or len(内容)!=1:
        return None
    文本块=内容[0]
    if 文本块['type']=='text':
        return 文本块['text']
    return None


偏应用=functools.partial


def 映射完成(结果:object)->dict:
    '把发送结算映射成任务结局'
    return {'status':'completed','detail':生成发送详情(结果)}


def 映射失败(错误:object)->dict:
    '发送失败也记成任务结局'
    return {'status':'failed','detail':str(错误)}


def 生成发送详情(结果:object)->str:
    '把发送结算映射成任务 detail 字符串'
    会话状态=结果.会话状态
    if 会话状态.种类=='running':
        return 'wait: '+str(结果.等待原因)
    退出码=会话状态.退出码
    信号=会话状态.信号
    原因=退出码 if 退出码 is not None else (信号 if 信号 is not None else 'unknown')
    return 'session exited: '+str(原因)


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
            原文=读取原文单文本(结果['content'] if 'content' in 结果 else None)
            if 原文 is None:
                return None
            return 做成文本结果(原文,结果字节)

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
            return [{'type':'text','text':渲染打开(输出值,结果字节)}]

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
            return 上下文.terminals.搭建(要求智能体(执行.智能体),请求).转字典()

        # 发送：前台等到结算，或立刻返回后台任务
        def 渲染发送结果(_参数:object,输出值:dict)->list:
            '后台报任务 id，前台渲染视口'
            if 输出值['kind']=='background':
                文本='started background job '+str(输出值['jobId'])
            else:
                文本=渲染发送(输出值,结果字节)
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
            原文=读取原文单文本(结果['content'] if 'content' in 结果 else None)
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
            所有者=要求智能体(执行.智能体)
            标识=打上会话标识(会话标识)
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
                            结局队列.put(映射完成(操作.结果值))
                        except Exception as 错误:
                            结局队列.put(映射失败(错误))
                    threading.Thread(target=监视发送,daemon=True).start()
                    return {'done':结局队列}
                编号=任务服务.启动({
                    'kind':'pty-send',
                    'label':str(标识)+': '+(文本 if len(文本)>0 else '(input)'),
                    'owner':所有者.id,
                    'outputLimitBytes':结果字节,
                    'output':[作成发送源(获取操作)],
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
            return [{'type':'text','text':渲染读取(输出值,结果字节)}]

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
                要求智能体(执行.智能体),
                打上会话标识(会话标识),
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
            标识=打上会话标识(会话标识)
            已关闭=上下文.terminals.关闭(要求智能体(执行.智能体),标识)
            return 关闭结果(标识,'closed' if 已关闭 else 'already-closing')

        # 只列出当前所有者的会话
        def 渲染列表结果(_参数:object,输出值:list)->list:
            '渲染会话列表文本块'
            return [{'type':'text','text':渲染列表(输出值,结果字节)}]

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
            快照列表=上下文.terminals.列出(要求智能体(执行.智能体))
            return tuple(快照.转字典() for 快照 in 快照列表)

        return 打开终端,发送,读取,关闭,列出


default=终端工具插件
