'轨迹请求头定义：系统提示变更与请求头事实'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 轨迹错误
lazy from ..支撑.轨迹节点 import 请求头,系统提示贡献,请求头贡献,轨迹信封
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['请求头定义']


class 请求头定义:
    '轨迹系统提示节点与请求头事实的生命周期'
    @staticmethod
    def 较新(左:object,右:object)->请求头|None:
        '两份请求头里较新的那份；都没有时为 None'
        if not isinstance(左,请求头):
            return 右 if isinstance(右,请求头) else None
        if not isinstance(右,请求头):
            return 左
        return 左 if (左.序号 or 0)>(右.序号 or 0) else 右

    @staticmethod
    def 系统匹配(事件:dict)->dict|None:
        '系统消息，以及非追加的表面操作'
        if 事件.get('type')=='system/message' or ('surfaceOp' in 事件 and 事件.get('surfaceOp')!='append'):
            return {'id':str(事件.get('seq')),'role':'start'}
        return None

    @staticmethod
    def 读先前头(读取器:dict)->请求头|None:
        '上一次请求头记录里的头'
        记录=读取器['previous']('trajectory-request-header')
        头=None if 记录 is None else 记录.get('state')
        return 头 if isinstance(头,请求头) else None

    @staticmethod
    def 系统开始(上下文:上下文,匹配:dict,读取器:dict)->object:
        '没有请求头时只留下已知文本；有头时在自己的位置贡献变更'
        事件=匹配['event']
        if 事件.get('type')=='assistant/live-chunk':
            raise 轨迹错误('系统提示只能来自耐久事件')
        先前记录=读取器['previous']('trajectory-system-message')
        先前=None if 先前记录 is None else 先前记录.get('state')
        状态=上下文.uiConversation.inspectSystemPrompt(先前,事件)
        节点=None if not isinstance(状态,dict) else 状态.get('effective')

        #表面不确定时，有请求头就把系统提示清空
        if isinstance(状态,dict) and 状态.get('uncertain'):
            头=请求头定义.读先前头(读取器)
            if 头 is None:
                return 状态
            提示=dict(头.提示 or {})
            提示['system']=''
            改=dict(状态)
            改['header']=请求头(
                序号=事件.get('seq'),时刻=事件.get('time'),
                位置=匹配.get('location'),提示=提示,
            )
            return 改

        #文本没变就沿用旧头
        先前头=None if not isinstance(先前,dict) else 先前.get('header')
        先前有效=None if not isinstance(先前,dict) else 先前.get('effective')
        先前文本=None if not isinstance(先前有效,dict) else 先前有效.get('text')
        引入=None if not isinstance(状态,dict) else 状态.get('introduced')
        没变=not isinstance(节点,dict) or 节点.get('text')==先前文本
        不更新=isinstance(引入,dict) and not 引入.get('update')
        if 没变 or 不更新:
            改={} if not isinstance(状态,dict) else dict(状态)
            if isinstance(先前头,请求头):
                改['header']=先前头
            return 改

        #否则按较新的头改系统提示
        上一=请求头定义.较新(先前头,请求头定义.读先前头(读取器))
        if 上一 is None:
            return 状态
        改=dict(状态)
        改['header']=上一.换系统提示(节点.get('text'),节点.get('seq'),节点.get('time'),匹配.get('location'))
        return 改

    @staticmethod
    def 系统更新(上下文:dict,_匹配:object=None)->object:
        '更新不改状态'
        return 上下文.get('state')

    @staticmethod
    def 系统视图(上下文:dict)->dict|None:
        '头的序号对上才贡献请求头，否则贡献系统提示文本'
        状态=上下文.get('state') or {}
        头=状态.get('header')
        起点=上下文.get('start') or {}
        起点事件=起点.get('event') or {}
        if isinstance(头,请求头) and 头.序号==起点事件.get('seq'):
            return 轨迹信封.构造(上下文,头.序号,请求头贡献(头=头))
        提示=状态.get('introduced')
        if isinstance(提示,dict) and 提示.get('text') not in (None,'') and 起点事件.get('type')=='system/message' and 起点事件.get('surfaceOp')=='append':
            return 轨迹信封.构造(上下文,提示.get('seq'),系统提示贡献(提示=提示))
        return None

    @staticmethod
    def 请求匹配(事件:dict)->dict|None:
        '请求头各开一条'
        if 事件.get('type')=='request/header':
            return {'id':str(事件.get('seq')),'role':'start'}
        return None

    @staticmethod
    def 请求开始(上下文:上下文,匹配:dict,读取器:dict)->请求头:
        '叠上一份请求头或更新的系统头'
        事件=匹配['event']
        if 事件.get('type')!='request/header':
            raise 轨迹错误('轨迹请求头只能由 request/header 触发')
        头=请求头定义.读先前头(读取器)
        系统记录=读取器['previous']('trajectory-system-message')
        系统状态=None if 系统记录 is None else 系统记录.get('state')
        系统头=None if not isinstance(系统状态,dict) else 系统状态.get('header')
        系统头较新=isinstance(系统头,请求头) and (not isinstance(头,请求头) or (系统头.序号 or 0)>(头.序号 or 0))
        if 系统头较新:
            先前提示=系统头.提示
        else:
            先前提示=None if not isinstance(头,请求头) else 头.提示
        系统=None if not isinstance(系统状态,dict) else 系统状态.get('effective')
        检视=上下文.uiConversation.inspectRequestPrompt(先前提示,事件,系统)
        提示=None if not isinstance(检视,dict) else 检视.get('prompt')
        变更=None if not isinstance(检视,dict) else 检视.get('change')
        if 变更 is None and 系统头较新:
            变更=系统头.变更
        return 请求头(
            序号=事件.get('seq'),时刻=事件.get('time'),
            位置=匹配.get('location'),提示=提示,变更=变更,
        )

    @staticmethod
    def 请求视图(上下文:dict)->dict|None:
        '有状态才贡献请求头'
        状态=上下文.get('state')
        if 状态 is None:
            return None
        return 轨迹信封.构造(上下文,状态.序号,请求头贡献(头=状态))

    @staticmethod
    def 登记(上下文:上下文):
        '登记轨迹系统提示节点和请求头事实'
        上下文.uiConversation.events.register({
            'kind':'trajectory-system-message',
            'target':'trajectory',
            'match':请求头定义.系统匹配,
            'start':请求头定义.系统开始,
            'update':请求头定义.系统更新,
            'buildViewNode':请求头定义.系统视图,
        })
        上下文.uiConversation.events.register({
            'kind':'trajectory-request-header',
            'target':'trajectory',
            'match':请求头定义.请求匹配,
            'start':请求头定义.请求开始,
            'update':请求头定义.系统更新,
            'buildViewNode':请求头定义.请求视图,
        })
