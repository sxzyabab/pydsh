'宿主运行器的常量、身份铸造与错误详情'
import re,traceback,threading
from ...依赖.schemastery import 自然数字段
from .生命周期 import 缺席服务列表

__all__=[
    '包名','配置','事件','启动锁','取当前线程','前缀模式','缺省超时毫秒',
    '动态插件标识','动态包标识','动态运行标识','审批请求标识','应用动态组',
    '缺席于','缺席插件消息','错误详情','格式化错误详情','克隆尝试',
]

包名='@deepseek-ai/dsh-cordis-host-runner'
前缀模式=re.compile(r'^[a-z]{3,6}\Z',re.ASCII)
缺省超时毫秒=5000
配置={
    'vmTimeoutMs':自然数字段(最小=1,默认值=缺省超时毫秒),
}

事件=threading.Event#一次性完成信号
启动锁=threading.Lock#启动表互斥
取当前线程=threading.get_ident

def 动态插件标识(标识):
    '宿主铸造的插件身份'
    return 标识

def 动态包标识(标识):
    '宿主铸造的包身份'
    return 标识

def 动态运行标识(标识):
    '宿主铸造的一次激活身份'
    return 标识

def 审批请求标识(标识):
    '宿主铸造的审批请求身份'
    return 标识

def 应用动态组(上下文,配置值=None):
    'cordis-dynamic 组的空入口'
    return
应用动态组.name='cordis-dynamic'

def 缺席于(上下文,运行):
    '已结算纤程仍缺席的服务名'
    if 'fiber' not in 运行:
        return []
    return 缺席服务列表(上下文,运行['fiber'])

def 缺席插件消息(标识):
    '进程内找不到该动态插件'
    return f'本进程没有动态插件 "{标识}" —— 可能已被移除，或随 DSH 重启丢失'

def 错误详情(错误):
    '抽出 message/stack 供转向与回执使用'
    if isinstance(错误,BaseException):
        消息=str(错误)
        if 消息=='':
            消息=type(错误).__name__
        详情={'message':消息}
        if 错误.__traceback__ is not None:
            详情['stack']=''.join(traceback.format_exception(错误))
        return 详情
    消息=getattr(错误,'message',None)
    if isinstance(消息,str):
        详情={'message':消息}
        栈=getattr(错误,'stack',None)
        if isinstance(栈,str):
            详情['stack']=栈
        return 详情
    return {'message':str(错误)}

def 格式化错误详情(失败):
    '给人看的失败文本'
    文='消息: '+失败['message']
    if 'stack' in 失败:
        文+='\n栈:\n'+失败['stack']
    return 文

def 克隆尝试(尝试):
    '快照用的尝试副本'
    副本=dict(尝试)
    副本['host']={**尝试['host'],'waitingFor':list(尝试['host']['waitingFor'])}
    副本['client']={**尝试['client'],'waitingFor':list(尝试['client']['waitingFor'])}
    if 'error' in 尝试:
        副本['error']=dict(尝试['error'])
    return 副本
