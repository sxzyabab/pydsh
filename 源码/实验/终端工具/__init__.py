'登记六种面向模型的持久终端工具，所有者是发起它们的智能体。后台 id 由任务层收集，发送开始前先记下那一次操作'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import functools,queue,threading
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 是否整值数
from ...依赖.schemastery import 布尔字段,整数字段
from ...终端.终端 import 终端会话标识,搭建请求,发送请求,读取请求
from ...内核.工具 import 工具定义工具,工具参数错误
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
from .异常 import 终端工具错误,终端配置错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['终端工具插件','配置']

@数据类(frozen=True)
class 终端工具部署:
    '校验后的终端工具部署设置'
    后台启用:bool
    结果字节:int

默认结果字节=256*1024
最小结果字节=64#截断回执里要保住计数器签发的 PTY 与任务 id
配置={
    'enableRunInBackground':布尔字段(默认值=True),
    'maxResultBytes':整数字段(默认值=默认结果字节),
}

会话状态模式={
    'oneOf':[
        {
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'kind':{'type':'string','required':True,'const':'running'},
            },
        },
        {
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'kind':{'type':'string','required':True,'const':'exited'},
                'exitCode':{'required':True,'oneOf':[{'type':'integer'},{'type':'null'}]},
                'signal':{'required':True,'oneOf':[{'type':'string'},{'type':'null'}]},
            },
        },
    ],
}

会话快照字段={
    'sessionId':{'type':'string','required':True},
    'name':{'type':'string'},
    'type':{'type':'string','required':True},
    'pid':{'type':'integer'},
    'status':{**会话状态模式,'required':True},
}

会话快照模式={
    'type':'object',
    'additionalProperties':False,
    'properties':会话快照字段,
}

后台任务输出模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'kind':{'type':'string','required':True,'const':'background'},
        'jobId':{'type':'string','required':True},
    },
}

def 要求智能体(智能体:object)->object:
    '终端工具要求发起智能体'
    if 智能体 is None:
        raise 终端工具错误('terminal tools require an initiating agent')
    return 智能体

def 打上会话标识(参数:dict)->object:
    '把参数里的 sessionId 打成 TerminalSessionId'
    标识=参数['sessionId']
    if not isinstance(标识,str) or len(标识)==0:
        raise 工具参数错误(['sessionId 必须是非空字符串'])
    return 终端会话标识(标识)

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
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记六种终端工具，并写入最少用法'
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        后台启用=配置值['enableRunInBackground'] if 'enableRunInBackground' in 配置值 else True
        结果字节=配置值['maxResultBytes'] if 'maxResultBytes' in 配置值 else 默认结果字节
        if not 是否整值数(结果字节) or 结果字节<最小结果字节:
            raise 终端配置错误('tool-terminal：maxResultBytes 必须是至少 '+str(最小结果字节)+' 的整数')
        部署=终端工具部署(后台启用,int(结果字节))
        后台启用=部署.后台启用
        结果字节=部署.结果字节
        def 收口内容(_执行:object,结果:dict)->list|None:
            '执行后封顶文本内容'
            原文=读取原文单文本(结果['content'] if 'content' in 结果 else None)
            if 原文 is None:
                return None
            return 做成文本结果(原文,结果字节)
        上下文.systemPrompt.段落({
            'name':'tool:pty',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_PTY'),
            'text':'Use a terminal session only when work needs persistent terminal state or interactive stdin; prefer shell/read/write/edit for bounded one-shot operations. Track every terminal session id and close sessions that no longer matter. An inferred_idle or timeout result does not prove the foreground command exited.',
        })

        # 打开持久会话，结果按字节上限封顶
        def 执行打开(参数:dict,执行元数据:object)->dict:
            '创建持久、所有者隔离的终端会话'
            类型=参数['type']
            if not isinstance(类型,str) or len(类型)==0:
                raise 工具参数错误(['type 必须是非空字符串'])
            请求=搭建请求.从原始(参数)
            return 上下文.terminals.搭建(
                要求智能体(执行元数据.智能体),
                请求,
            ).转字典()
        def 呈现打开(参数:dict)->dict:
            '打开终端的通用卡片'
            显示名=参数['name'] if 'name' in 参数 else None
            标题后缀=显示名 if 显示名 is not None else 参数['type']
            return {'card':'generic','title':'打开终端 '+str(标题后缀),'kind':'execute'}
        def 渲染打开结果(_参数:object,输出值:dict)->list:
            '渲染打开结果文本块'
            return [{'type':'text','text':渲染打开(输出值,结果字节)}]
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'terminal_open',
            'description':'用已登记的后端类型创建持久、按所有者隔离的终端会话。用于必须在多次工具调用之间保留的 shell 或 REPL 状态。',
            'parameters':{
                'type':{'type':'string','required':True,'description':'已登记的终端后端类型，通常是 "shell"。'},
                'name':{'type':'string','description':'可选的、仅所有者可见的显示名，例如 "main" 或 "gdb"。'},
                'cwd':{'type':'string','description':'初始工作目录。默认是部署的工作区根目录。'},
            },
            'finalizeContent':收口内容,
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        **会话快照字段,
                        'motd':{'type':'string','required':True},
                    },
                },
                'render':渲染打开结果,
            },
            'execute':执行打开,
            'presentCall':呈现打开,
        }))

        # 发送：前台等到结算，或立刻返回后台任务
        def 执行发送(参数:dict,执行元数据:object)->dict:
            '前台等待结算，或后台立刻返回任务 id'
            # 缺席 submit 时默认提交回车
            所有者=要求智能体(执行元数据.智能体)
            标识=打上会话标识(参数)
            提交=True if 'submit' not in 参数 or 参数['submit'] is None else 参数['submit']
            请求=发送请求(参数['text'],提交)
            # 后台先把操作留空，任务层开拉时才能读到这一次发送
            if 'run_in_background' in 参数 and 参数['run_in_background'] is True:
                if not 后台启用:
                    raise 工具参数错误(['background terminal sends are disabled by tool-terminal configuration'])
                任务服务=上下文.获取服务('jobs',False)
                if 任务服务 is None:
                    raise 终端工具错误('background terminal sends require @deepseek-ai/dsh-jobs and @deepseek-ai/dsh-tool-jobs')
                文本=参数['text'] if 'text' in 参数 and 参数['text'] is not None else ''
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
        def 呈现发送(参数:dict)->dict:
            '后台用通用卡，前台用终端卡'
            if 'run_in_background' in 参数 and 参数['run_in_background'] is True:
                return {
                    'card':'generic',
                    'title':'在后台发送到终端 '+str(参数['sessionId']),
                    'kind':'execute',
                    'rawInput':参数['text'],
                }
            标题=参数['text'] if 'text' in 参数 and 参数['text'] is not None and len(参数['text'])>0 else '(发送输入)'
            return {
                'card':'terminal',
                'title':标题,
                'description':'终端 '+str(参数['sessionId']),
            }
        def 呈现发送结果(参数:dict,结果:dict)->dict|None:
            '后台或错误不渲染；否则终端输出卡'
            if ('run_in_background' in 参数 and 参数['run_in_background'] is True) or ('isError' in 结果 and 结果['isError']):
                return None
            原文=读取原文单文本(结果['content'] if 'content' in 结果 else None)
            if 原文 is None:
                return None
            return {'card':'terminal','output':原文}
        发送参数={
            'sessionId':{'type':'string','required':True,'description':'terminal_open 或 terminal_list 返回的终端会话 id。'},
            'text':{'type':'string','required':True,'description':'写到终端的 UTF-8 文本。'},
            'submit':{'type':'boolean','description':'在文本后提交 Enter（默认 true）。控制字符或未完成的 REPL 输入设为 false。'},
        }
        if 后台启用:
            发送参数['run_in_background']={
                'type':'boolean',
                'description':'立即返回作业 id；用 job_output 收集，或用 job_kill 停止。',
            }
        发送描述=('向持久终端发送文本。默认会提交 Enter，并等待提示符、标准输入等待、输出静默、超时或会话退出。'
            +(' 后台模式返回供 job_output 或 job_kill 使用的作业 id。' if 后台启用 else ''))
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'terminal_send',
            'description':发送描述,
            'parameters':发送参数,
            'finalizeContent':收口内容,
            'output':{
                'schema':{
                    'oneOf':[
                        后台任务输出模式,
                        {
                            'type':'object',
                            'additionalProperties':False,
                            'properties':{
                                'kind':{'type':'string','required':True,'const':'foreground'},
                                'viewport':{'type':'string','required':True},
                                'waitReason':{
                                    'type':'string',
                                    'required':True,
                                    'enum':['stdin_read','inferred_idle','timeout','session_exit'],
                                },
                                'sessionStatus':{**会话状态模式,'required':True},
                                'truncated':{'type':'boolean','required':True},
                            },
                        },
                    ],
                },
                'render':渲染发送结果,
                'presentationMeta':发送呈现元,
            },
            'execute':执行发送,
            'presentCall':呈现发送,
            'presentResult':呈现发送结果,
        }))

        # 读取一页回滚，不往终端写
        def 执行读取(参数:dict,执行元数据:object)->dict:
            '读回滚页，不发送输入'
            偏移=None
            行数=None
            if 'offset' in 参数 and 参数['offset'] is not None:
                偏移=参数['offset']
                if not 是否整值数(偏移) or 偏移<0:
                    raise 工具参数错误(['PTY 读取偏移必须是非负整数'])
                偏移=int(偏移)
            if 'count' in 参数 and 参数['count'] is not None:
                行数=参数['count']
                if not 是否整值数(行数) or 行数<=0:
                    raise 工具参数错误(['PTY 读取行数必须是正整数'])
                行数=int(行数)
            return 上下文.terminals.读取回滚(
                要求智能体(执行元数据.智能体),
                打上会话标识(参数),
                读取请求(偏移,行数),
            ).转字典()
        def 渲染读取结果(_参数:object,输出值:dict)->list:
            '渲染读取结果文本块'
            return [{'type':'text','text':渲染读取(输出值,结果字节)}]
        def 呈现读取(参数:dict)->dict:
            '读取终端的通用卡片'
            return {'card':'generic','title':'读取终端 '+str(参数['sessionId']),'kind':'read','rawInput':参数}
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'terminal_read',
            'description':'从持久终端读取一页有界的保留输出，不发送输入。',
            'parameters':{
                'sessionId':{'type':'string','required':True,'description':'终端会话 id。'},
                'offset':{'type':'number','description':'相对最新一行的行偏移（默认 0）。'},
                'count':{'type':'number','description':'请求的行数（默认 500；后端上限仍然生效）。'},
            },
            'finalizeContent':收口内容,
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'text':{'type':'string','required':True},
                        'totalLines':{'type':'integer','required':True},
                        'lineBegin':{'type':'integer','required':True},
                        'lineEnd':{'type':'integer','required':True},
                        'truncated':{'type':'boolean','required':True},
                    },
                },
                'render':渲染读取结果,
            },
            'execute':执行读取,
            'presentCall':呈现读取,
        }))

        # 关闭已拥有的会话，并等到进程树消失
        def 执行关闭(参数:dict,执行元数据:object)->dict:
            '关闭一次已拥有会话并等待进程树消失'
            标识=打上会话标识(参数)
            已关闭=上下文.terminals.关闭(
                要求智能体(执行元数据.智能体),
                标识,
            )
            return {
                'sessionId':标识,
                'outcome':'closed' if 已关闭 else 'already-closing',
            }
        def 渲染关闭结果(_参数:object,输出值:dict)->list:
            '渲染关闭结果文本块'
            if 输出值['outcome']=='closed':
                文本='closed terminal session '+str(输出值['sessionId'])
            else:
                文本='terminal session '+str(输出值['sessionId'])+' was already closing'
            return [{'type':'text','text':文本}]
        def 呈现关闭(参数:dict)->dict:
            '关闭终端的通用卡片'
            return {'card':'generic','title':'关闭终端 '+str(参数['sessionId']),'kind':'delete'}
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'terminal_close',
            'description':'关闭一个持久终端，并等到它捕获的、由它拥有的进程树消失。',
            'parameters':{
                'sessionId':{'type':'string','required':True,'description':'终端会话 id。'},
            },
            'finalizeContent':收口内容,
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'sessionId':{'type':'string','required':True},
                        'outcome':{'type':'string','required':True,'enum':['closed','already-closing']},
                    },
                },
                'render':渲染关闭结果,
            },
            'execute':执行关闭,
            'presentCall':呈现关闭,
        }))

        # 只列出当前所有者的会话
        def 执行列表(_参数:object,执行元数据:object)->list:
            '列出本所有者快照'
            快照列表=上下文.terminals.列出(
                要求智能体(执行元数据.智能体),
            )
            结果=[]
            for 快照 in 快照列表:
                结果.append(快照.转字典())
            return 结果
        def 渲染列表结果(_参数:object,输出值:list)->list:
            '渲染会话列表文本块'
            return [{'type':'text','text':渲染列表(输出值,结果字节)}]
        def 呈现列表()->dict:
            '列出会话的通用卡片'
            return {'card':'generic','title':'列出终端会话','kind':'read'}
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'terminal_list',
            'description':'列出当前智能体拥有的持久终端会话。',
            'parameters':{},
            'finalizeContent':收口内容,
            'output':{
                'schema':{'type':'array','items':会话快照模式},
                'render':渲染列表结果,
            },
            'execute':执行列表,
            'presentCall':呈现列表,
        }))

default=终端工具插件
