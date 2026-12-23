'派发会话：im/message 瀑布最内层的监听器，把没人接手的消息交给该来源的派发会话'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import threading
if 仅类型检查:
    from .协议 import 准入规则,派发配置
    from .会话 import 会话宿主
from .异常 import 即时通讯配置错误
from .协议 import 转义属性

__all__=['派发者','派发登记','绑定队列','聊天头','派发键','组合变更原因','派发主人']

派发主人='dispatcher'
组合变更原因='dispatcher:composition'
派发键前缀='im:dispatcher'


def 派发键(来源标识:str)->str:
    '一个来源的派发会话键'
    return 派发键前缀+':'+来源标识


def 聊天头(聊天:dict)->str:
    '一条派发消息前的头：<im-chat key="…" source="…" type="…" />'
    return ('<im-chat key="'+转义属性(聊天['key'])+'" source="'+转义属性(聊天['source'])
        +'" type="'+转义属性(聊天['ref']['type'])+'" />')


class 绑定队列:
    '一个派发会话的绑定更新串行，聊天之间并行'

    def __init__(自身):
        '空队列'
        自身._尾=threading.Lock()
        自身._队尾完成=None

    def 运行(自身,更新:可调用)->object:
        '等更早的更新落定再跑这次'
        with 自身._尾:
            上一条=自身._队尾完成
        if 上一条 is not None:
            上一条.wait()
        完成=threading.Event()
        with 自身._尾:
            自身._队尾完成=完成
        try:
            return 更新()
        finally:
            完成.set()


class 派发者:
    '一个派发会话：决定、绑定并投递进它那一个会话；自己不持有任何存储'

    def __init__(自身,键:str,配置:派发配置,会话宿主:会话宿主,绑定:绑定队列):
        '配置是已解析的派发配置，会话宿主提供 ensure/get/of/deliveredTo/reset'
        自身.键=键
        自身.配置=配置
        自身.会话宿主=会话宿主
        自身.绑定=绑定
        if not _是绝对路径(配置.工作目录):
            raise 即时通讯配置错误(f'即时通讯派发会话的工作目录 {配置.工作目录!r} 必须是绝对路径')

    def 处理(自身,参数:dict)->dict:
        '派发一条没有别的监听器接手的消息'
        消息=参数['message']
        if 消息['sender']['self'] or not 消息['addressed']:
            return {'kind':'ignored'}
        记录=自身.确保(参数)
        先前=自身.会话宿主.已投递到(自身.键,消息['key'])
        if 先前 is not None:
            return {'kind':'handled','by':派发主人,'sessions':[先前]}
        参数['deliver'](记录['sessionId'],{
            'mode':自身.配置.投递,
            'media':True,
            'header':聊天头(消息['chat']),
        })
        return {'kind':'handled','by':派发主人,'sessions':[记录['sessionId']]}

    def 确保(自身,参数:dict)->dict:
        '建或刷新派发会话，把事件所在的聊天并进它的绑定。组合变了的会话先重置'

        def 更新():
            '一次绑定更新；读到别处刚提交的记录时以最新一条为准'
            组合=自身.配置.转组合()
            已知=自身.会话宿主.获取(自身.键)
            if 已知 is not None and 已知['composition']!=组合:
                自身.会话宿主.重置(自身.键,组合变更原因,{'expectedGeneration':已知['generation']})
                已知=自身.会话宿主.获取(自身.键)
            返回=自身.会话宿主.确保({
                'key':自身.键,
                'owner':派发主人,
                'composition':组合,
                'bindings':并入绑定(已知['bindings'] if 已知 is not None else [],参数),
                'output':自身.配置.输出,
            })
            return 返回
        return 自身.绑定.运行(更新)


class 派发登记:
    '配了派发会话的来源们。来源加上时建、撤回时丢；来源不在，派发就收不到消息'

    def __init__(自身,会话宿主:会话宿主):
        '会话宿主是 ctx.im.sessions 的实现'
        自身.会话宿主=会话宿主
        自身.锁=threading.RLock()
        自身.按来源={}
        自身.队列={}

    def 构造(自身,来源:准入规则)->派发者|None:
        '只造一个来源的派发者，不登记。没配派发就是 None'
        派发=来源.派发
        if 派发 is None:
            return None
        键=派发键(来源.标识)
        with 自身.锁:
            队列=自身.队列.get(键)
            if 队列 is None:
                队列=绑定队列()
                自身.队列[键]=队列
        return 派发者(键,派发,自身.会话宿主,队列)

    def 更新(自身,来源:准入规则,在场:bool):
        '登记或摘掉一个来源的派发者'
        派发者实例=自身.构造(来源) if 在场 else None
        with 自身.锁:
            if 派发者实例 is None:
                自身.按来源.pop(来源.标识,None)
            else:
                自身.按来源[来源.标识]=派发者实例

    def 处理(自身,参数:dict)->dict:
        '派发一条没人接手的消息'
        with 自身.锁:
            派发者实例=自身.按来源.get(参数['source'].标识)
        if 派发者实例 is None:
            return {'kind':'ignored'}
        return 派发者实例.处理(参数)

    def 指引(自身,智能体:object)->str:
        '那个共享派发提示词段落的文本：这个智能体跑的是哪个派发会话的指引，别的智能体是空串'
        if 智能体 is None:
            return ''
        记录=自身.会话宿主.属于(智能体.session.id)
        if 记录 is None:
            return ''
        with 自身.锁:
            for 派发者实例 in 自身.按来源.values():
                if 派发者实例.键==记录['key']:
                    return 派发者实例.配置.提示
        return ''


def 并入绑定(绑定表:list,参数:dict)->list:
    '已知绑定加上这条消息所在的聊天（或刷新它的写授权）；第一个聊天成为主场'
    聊天=参数['message']['chat']['key']
    可写=参数['source'].可写 is True
    for 绑定 in 绑定表:
        if 绑定['chat']==聊天:
            结果=[]
            for 项 in 绑定表:
                if 项['chat']!=聊天:
                    结果.append(项)
                    continue
                新的=dict(项)
                新的['writable']=可写
                结果.append(新的)
            return 结果
    新的={'chat':聊天,'writable':可写}
    if len(绑定表)==0:
        新的['home']=True
    return list(绑定表)+[新的]


def _是绝对路径(路径:str)->bool:
    'Windows 与 POSIX 两种绝对路径都认'
    if len(路径)>=3 and 路径[1]==':' and 路径[2] in '\\/':
        return True
    return 路径.startswith('/')
