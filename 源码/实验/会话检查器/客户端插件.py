'会话检查器的浏览器半边：右栏标签与按会话复用的日志、对话来源'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import weakref#模型按会话实例回收
lazy from .视图.会话日志.模型 import 会话日志模型
lazy from .视图.聊天节点.模型 import 聊天节点模型
lazy from .视图.ui_视图 import 会话检查器视图
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['会话检查器插件']


class 会话检查器插件:
    '登记侧栏页。每个会话绑定只建一套模型'
    依赖=['slots','sessions','uiSession','uiConversation','sidebarRightTabs']

    def __init__(自身,上下文:上下文,配置值:object=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 标题()->str:
            '侧栏和引导用的标题'
            return '会话数据诊断'#中文原文

        def 说明()->str:
            '引导说明'
            return '在侧边栏分析当前会话原始日志和聊天分组数据'#中文原文

        def 登记标签()->object:
            '登记侧栏种类和引导'
            return 上下文.sidebarRightTabs.登记(
                '@deepseek-ai/dsh-experimental-session-inspector',
                'session-inspector-log',
                标题,
                向导表=({'id':'open','order':60,'title':标题,'description':说明},),
            )#拆除器

        上下文.副作用(登记标签,'session-inspector: sidebar tab')#标签寿命
        模型表=weakref.WeakKeyDictionary()#会话实例到注入面

        def 注入(会话标识:object,*位置参数:object)->dict:
            '按会话复用模型。弱键是这份界面会话'
            绑定=上下文.sessions.binding(会话标识)
            if 绑定 is None:
                raise LookupError('session-inspector: unknown Session '+str(会话标识))#上游原文
            会话=绑定.session#可弱引用的实例
            来源=模型表.get(会话)
            if 来源 is None:
                def 保持会话通知():
                    '界面会话的快照监听只在有人订时才挂，表格按事实名醒来，所以这里替它挂上'
                    def 空变化(*_忽略:object):
                        '快照失效由表格重读处理，这里只要事件别断'
                        return None
                    退订=绑定.session.订(空变化)
                    def 拆():
                        '会话作用域结束'
                        退订()
                    return 拆
                绑定.ctx.副作用(保持会话通知,'session-inspector: session snapshot')
                对话=上下文.uiConversation.binding(绑定)
                聊天=聊天节点模型(上下文,对话,绑定.ctx)
                日志=会话日志模型(上下文,绑定.eventSource,绑定.ctx)

                def 记录类型(行键:str,模式:str,聊天模型:聊天节点模型=聊天,日志模型:会话日志模型=日志)->object:
                    '不额外订阅，只读当前类型'
                    记录仓=聊天模型.行记录(行键) if 模式=='chat-node' else 日志模型.行记录(行键)
                    if 记录仓 is None:
                        return None
                    快照=记录仓.读快照()
                    if not isinstance(快照,dict):
                        return None
                    return 快照.get('type')

                def 日志目标(行键:str,日志模型:会话日志模型=日志)->dict|None:
                    '选中日志行在主对话里的位置'
                    日志锚=日志模型.聊天锚(行键)
                    if 日志锚 is None:
                        return None
                    事件=日志锚['event']
                    增量块=日志锚.get('chunk')#助手子行才有增量
                    数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
                    回合=数据.get('turn') if isinstance(数据.get('turn'),(int,float)) and not isinstance(数据.get('turn'),bool) else None
                    步骤号=数据.get('step') if isinstance(数据.get('step'),(int,float)) and not isinstance(数据.get('step'),bool) else None
                    类型=事件.get('type')
                    调用=None
                    if 类型=='tool/call':
                        调用=事件.get('data',{}).get('callId')
                    elif 类型=='tool/result':
                        消息=事件.get('data',{}).get('message') if isinstance(事件.get('data'),dict) else None
                        来源=消息.get('source') if isinstance(消息,dict) else None
                        调用=来源.get('callId') if isinstance(来源,dict) else None
                    elif isinstance(数据.get('subCallId'),str):
                        调用=数据.get('subCallId')
                    elif isinstance(增量块,dict) and 增量块.get('type')=='tool-call-delta':
                        调用=增量块.get('id')
                    elif isinstance(增量块,dict) and 增量块.get('type')=='block-end' and isinstance(增量块.get('block'),dict) and 增量块['block'].get('type')=='tool-call':
                        调用=增量块['block'].get('id')
                    根调用=数据.get('rootCallId') if isinstance(数据.get('rootCallId'),str) else 调用
                    部位=None
                    if isinstance(增量块,dict):
                        if 增量块.get('type')=='reasoning-delta':
                            部位='reasoning'
                        elif 增量块.get('type')=='text-delta':
                            部位='response'
                        else:
                            块类型=None
                            if 增量块.get('type')=='block-start':
                                块类型=增量块.get('blockType')
                            elif 增量块.get('type')=='block-end' and isinstance(增量块.get('block'),dict):
                                块类型=增量块['block'].get('type')
                            if 块类型=='reasoning':
                                部位='reasoning'
                            elif 块类型=='text':
                                部位='response'
                    目标={'anchorSeq':事件.get('seq')}
                    if 类型 in ('assistant/message','assistant/attempt','assistant/live-chunk'):
                        目标['nodeKind']='assistant-step'#对话里的助手步骤
                    if 回合 is not None:
                        目标['turn']=回合
                    if 步骤号 is not None:
                        目标['step']=步骤号
                    if 调用 is not None:
                        目标['callId']=调用
                    if 根调用 is not None and 根调用!=调用:
                        目标['rootCallId']=根调用
                    if 部位 is not None:
                        目标['groupPart']=部位
                    return 目标

                def 选取行(目标:dict,模式:str,聊天模型:聊天节点模型=聊天,日志模型:会话日志模型=日志,对话绑定:object=对话)->str|None:
                    '对话分组直接匹配。日志再补上锚点和回合步骤'
                    if 模式=='chat-node':
                        return 聊天模型.选取(目标)

                    #分组键对上根条目后，取出这一组
                    快照=对话绑定.读快照()
                    视图=快照.视图面
                    分组=视图.grouped('chat')
                    引用=None
                    if 目标.get('groupKey') is not None and 分组 is not None:
                        for 条目 in 分组.entries or []:
                            if isinstance(条目,dict) and 条目.get('kind')=='group' and 条目.get('key')==目标.get('groupKey'):
                                引用=条目
                                break
                    组快照=None
                    if isinstance(引用,dict) and 引用.get('kind')=='group':
                        组快照=分组.组(引用.get('key'))
                    节点键=目标.get('nodeKey')

                    #节点键空着时，改拿这一组的第一个成员
                    if 节点键 is None and isinstance(组快照,dict):
                        成员=组快照.get('members') or []
                        if len(成员)>0 and isinstance(成员[0],dict):
                            节点键=成员[0].get('key')
                    节点=None

                    #读到节点位置后，把锚点、种类和回合步骤补进日志选取
                    if 节点键 is not None:
                        聊天视图=视图.get('chat')
                        节点仓库=None if not isinstance(聊天视图,dict) else 聊天视图.get('nodes')
                        if 节点仓库 is not None:
                            节点=节点仓库.get(节点键)
                    位置=节点.get('location') if isinstance(节点,dict) else None
                    补充={}
                    if isinstance(节点,dict):
                        补充['anchorSeq']=节点.get('anchorSeq')
                        补充['nodeKind']=节点.get('kind')
                    种类=位置.get('kind') if isinstance(位置,dict) else None
                    if 种类 in ('turn','step') and isinstance(位置.get('turn'),dict):
                        补充['turn']=位置['turn'].get('turn')
                    if 种类=='step' and isinstance(位置.get('step'),dict):
                        补充['step']=位置['step'].get('step')
                    合并=dict(目标)
                    合并.update(补充)
                    return 日志模型.选取(合并)

                def 加载更早(会话:object=绑定.session):
                    '会话现在同步返回'
                    会话.loadOlder()

                对象表=聊天.对象(会话标识)
                来源={
                    '对话模型':聊天,
                    '日志模型':日志,
                    '会话':绑定.session,
                    '对象引用':对象表['reference'],
                    '对象行':对象表['row'],
                    'recordType':记录类型,
                    'loadOlder':加载更早,
                    'logChatTarget':日志目标,
                    'pickRow':选取行,
                }
                模型表[会话]=来源
            return 来源

        def 登记页()->object:
            '等右栏标签槽声明后再登记这一页'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab',
                'key':'@deepseek-ai/dsh-experimental-session-inspector',#和标签同一标识
                'inject':注入,
            },会话检查器视图)

        上下文.slots.inject('sidebar.right.pane.tab',登记页)#等槽声明

default=会话检查器插件

