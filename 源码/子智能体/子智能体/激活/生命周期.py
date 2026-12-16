import uuid
from dataclasses import dataclass as 数据类
from ....依赖.工具 import 获取内部数据#读事件总线内部成员
from ....内核.智能体 import 折叠已消费工作
from ..类型.类型 import 子智能体运行标识

def 渲染抛值(抛出值):
    '渲染任何监听器抛出的值，不让强制转换逃出隔离'
    try:
        if isinstance(抛出值,BaseException):
            return 抛出值.__class__.__name__+': '+str(抛出值)
        return str(抛出值)
    except TypeError:
        return '<不可渲染的抛出值>'

def 创建生命周期发出(上下文,载体):
    '建造本缝每条边都经其发布的带隔离生命周期发射器。每个监听器独立隔离：同步抛出会被记录，而不饿死对等监听器'
    def 发出(名称,信息,父智能体=None):
        '发布一条生命周期边'
        if 父智能体 is None:
            派发参数=[名称,信息]
        else:
            派发参数=[载体(父智能体),名称,信息]
        事件总线=获取内部数据(上下文,'属性链')['事件']#不经壳
        for 回调 in 获取内部数据(事件总线,'解析监听器')(事件总线,'emit',派发参数):
            try:
                回调(信息)
            except BaseException as 错误:
                上下文.日志.警告('subagent: '+名称+' listener threw: '+渲染抛值(错误))
    return 发出

def 纪元停止原因(事件列表):
    '本子体纪元为何结束，供终态生命周期边与管理器自己的父投递使用。子体自己的日志是权威。事件为 dict'
    折叠=折叠已消费工作(事件列表)
    结束=折叠['end'] if isinstance(折叠,dict) and 'end' in 折叠 else None
    丢弃未跑=折叠['droppedUnrun'] if isinstance(折叠,dict) and 'droppedUnrun' in 折叠 else None
    种类=None
    if isinstance(结束,dict) and 'data' in 结束 and isinstance(结束['data'],dict):
        原因=结束['data']['reason'] if 'reason' in 结束['data'] else None
        种类=原因['kind'] if isinstance(原因,dict) and 'kind' in 原因 else None
    if 种类=='max-tokens':
        return 'max-tokens'
    if 种类=='aborted' or 种类=='interrupted':
        return 'aborted'
    if 种类=='error':
        return 'error'
    if 种类=='blocked':
        return 'refusal'
    if 种类 is None or 种类=='completed':
        return 'aborted' if 丢弃未跑 else 'completed'
    return 'error'

@数据类
class 激活观察者:
    '一次驻留纪元的开始边和结算边。事件载荷仍是线上的身份字典'
    开始:object
    结算:object

def 创建激活观察者(发出,提供方,子标识,父智能体):
    '为一次本地或外部激活的驻留纪元建造观察者。驻留前的创建失败不发生命周期边'
    身份={'runId':子智能体运行标识(str(uuid.uuid4())),'provider':提供方,'id':子标识,'local':False}#开始时还不知道是不是本地
    def 开始(子=None):
        '纪元驻留后发布开始边。本地子是智能体，外部执行为空'
        身份['local']=子 is not None
        发出('subagent/start',身份,父智能体)
    def 结算(结果):
        '拆除结局已知后恰好发布一次终态边。结果为子智能体结果'
        载荷=dict(身份)
        载荷['stopReason']=结果['stopReason']
        输出=结果['output'] if 'output' in 结果 and 结果['output'] is not None else []
        if len(输出)>0:
            载荷['lastAssistantMessage']=输出
        发出('subagent/end',载荷,父智能体)
    return 激活观察者(开始,结算)
