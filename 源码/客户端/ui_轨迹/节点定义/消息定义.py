'轨迹消息定义：收件箱拼接、用户消息、插话与上下文'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 轨迹错误
lazy from ..支撑.轨迹节点 import 用户消息,转向消息,上下文消息,消息贡献,轨迹信封
lazy from .轨迹表投影 import 轨迹投影工具,空待处理
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['待处理名单','消息定义']


class 待处理名单:
    '收件箱待处理名单的拼接链。删除且未取消时摊平，否则只记新插入的一段'
    @staticmethod
    def 摊平(待处理:object)->list:
        '把嵌套的拼接链摊成一份完整待处理名单'
        拼接链=[]
        当前=待处理
        while isinstance(当前,dict) and 当前.get('kind')=='splice':
            拼接链.append(当前)
            当前=当前.get('previous')
        名单=list(当前.get('ids') or []) if isinstance(当前,dict) else []
        for 片 in reversed(拼接链):
            起=片.get('start') or 0
            删=片.get('removedCount') or 0
            名单[起:起+删]=list(片.get('inserted') or [])
        return 名单

    @staticmethod
    def 拼接(先前待处理:object,拼接:dict)->dict:
        '按一条 agent/inbox/spliced 推出新的待处理与认领集'
        插入=[身份.get('id') for 身份 in 拼接.get('inserted') or [] if isinstance(身份,dict)]
        删除数=拼接.get('removedCount') or 0

        #删除且未取消时，把链摊平再改这一段
        if 删除数>0 and 拼接.get('outcome')!='canceled':
            待处理=待处理名单.摊平(先前待处理)
            起=拼接.get('start') or 0
            被删=待处理[起:起+删除数]
            待处理[起:起+删除数]=插入
            return {'pending':{'kind':'snapshot','ids':待处理},'currentClaimed':set(被删)}

        #否则只把新插入从认领里拿掉
        已认领=set(() if 先前待处理 is None else 先前待处理.get('currentClaimed') or ())
        for 标识 in 插入:
            已认领.discard(标识)
        return {
            'pending':{
                'kind':'splice',
                'previous':先前待处理,
                'start':拼接.get('start') or 0,
                'removedCount':删除数,
                'inserted':插入,
            },
            'currentClaimed':已认领,
        }


class 消息定义:
    '轨迹消息生命周期：收件箱拼接、用户消息、插话与上下文'
    @staticmethod
    def 收件箱匹配(事件:dict)->dict|None:
        '下一步收件箱拼接才开一条'
        数据=事件.get('data')
        if 事件.get('type')=='agent/inbox/spliced' and isinstance(数据,dict) and 数据.get('target')=='next-step':
            return {'id':str(事件.get('seq')),'role':'start'}
        return None

    @staticmethod
    def 收件箱开始(_上下文:dict,匹配:dict,读取器:dict)->dict:
        '按耐久顺序叠一条下一步拼接'
        事件=匹配['event']
        if 事件.get('type')!='agent/inbox/spliced':
            raise 轨迹错误('轨迹收件箱只能由 agent/inbox/spliced 触发')
        上一=读取器['previous']('trajectory-inbox-next-step')
        先前待处理=空待处理
        if 上一 is not None:
            先前待处理=(上一.get('state') or {}).get('pending') or 空待处理
        return 待处理名单.拼接(先前待处理,事件.get('data') or {})

    @staticmethod
    def 原样(上下文:dict,_匹配:object=None)->object:
        '更新不改状态'
        return 上下文.get('state')

    @staticmethod
    def 不发布(_匹配:object=None)->str:
        '收件箱不进入视图'
        return 'none'

    @staticmethod
    def 匹配(事件:dict)->dict|None:
        '用户或开发者消息各开一条'
        if 事件.get('type') in ('user/message','developer/message'):
            return {'id':str(事件.get('seq')),'role':'start'}
        return None

    @staticmethod
    def 开始(_上下文:dict,匹配:dict,读取器:dict)->用户消息|转向消息|上下文消息:
        '开发者消息和注入来源记成上下文；被认领的用户消息记成转向'
        事件=匹配['event']
        类型=事件.get('type')

        #开发者消息记成上下文
        if 类型=='developer/message':
            消息=(事件.get('data') or {}).get('message') or {}
            来源=消息.get('source')
            return 上下文消息(
                种类='context',序号=事件.get('seq'),时刻=事件.get('time'),
                内容=tuple(消息.get('content') or ()),来源=来源,
                生产者=轨迹投影工具.上下文出处(来源),形态=轨迹投影工具.上下文表单(来源),
            )
        if 类型!='user/message':
            raise 轨迹错误('轨迹消息只能由 user/message 或 developer/message 触发')

        #非用户来源也记成上下文
        数据=事件.get('data') or {}
        来源=数据.get('source') or {}
        if 来源.get('kind')!='user':
            return 上下文消息(
                种类='context',序号=事件.get('seq'),时刻=事件.get('time'),
                内容=tuple(数据.get('content') or ()),来源=数据.get('source'),
                生产者=轨迹投影工具.上下文出处(数据.get('source')),
                形态=轨迹投影工具.上下文表单(数据.get('source')),
            )

        #被收件箱认领的用户消息记成转向，否则是用户
        上一=读取器['previous']('trajectory-inbox-next-step')
        已认领=set()
        if 上一 is not None:
            已认领=(上一.get('state') or {}).get('currentClaimed') or set()
        if str(数据.get('id')) in 已认领:
            return 转向消息(
                种类='steering',序号=事件.get('seq'),时刻=事件.get('time'),
                内容=tuple(数据.get('content') or ()),来源=数据.get('source'),
                消息标识=数据.get('id'),
            )
        return 用户消息(
            种类='user',序号=事件.get('seq'),时刻=事件.get('time'),
            内容=tuple(数据.get('content') or ()),来源=数据.get('source'),
        )

    @staticmethod
    def 视图(上下文:dict)->dict|None:
        '有状态才贡献节点'
        状态=上下文.get('state')
        if 状态 is None:
            return None
        return 轨迹信封.构造(上下文,状态.序号,消息贡献(节点=状态))

    @staticmethod
    def 登记(上下文:上下文):
        '登记轨迹收件箱分类和消息记录'
        上下文.uiConversation.events.register({
            'kind':'trajectory-inbox-next-step',
            'match':消息定义.收件箱匹配,
            'start':消息定义.收件箱开始,
            'update':消息定义.原样,
            'publication':消息定义.不发布,
        })
        上下文.uiConversation.events.register({
            'kind':'trajectory-input-message',
            'target':'trajectory',
            'match':消息定义.匹配,
            'start':消息定义.开始,
            'update':消息定义.原样,
            'buildViewNode':消息定义.视图,
        })
