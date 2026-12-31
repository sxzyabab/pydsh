'每个会话一份与目标无关的装配'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....依赖.cordis import 服务
lazy from ....工具.线程调度 import 线程调度器#高频流合并到 D3
lazy from ....工具.值 import 带值弱映射
lazy from .事件注册表 import 会话事件注册表
lazy from .视图注册表 import 会话视图注册表
lazy from .组注册表 import 会话组注册表
lazy from .用户文本注册表 import 用户文本注册表
lazy from .组装.组装器 import 会话节点组装器
lazy from .既往图像 import 既往图像缓存
lazy from ..异常 import 对话错误
lazy from ..约定.快照 import 对话快照
lazy from ..约定.系统提示 import 系统提示工具
lazy from ..约定.请求检视 import 请求检视工具
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话存储

__all__=['界面会话']

帧合并毫秒=48#上游隔三帧再刷（约 60Hz 的 48 毫秒），服务端没有 vsync，按时间等价


class 目标快照源:
    '份额里只交取快照与订。源对象不进组件属性，带回调所以不冻结。'

    def __init__(自身,取快照:可调用,订:可调用):
        '记下两个入口'
        自身.取快照=取快照
        自身.订=订


class 绑定记录:
    '''一份会话绑定在界面会话里的登记。
    登记完成后回填作用域拆除器，所以不冻结。'''

    def __init__(自身,source:object,binding:绑定会话):
        '登记来源与绑定，拆除器稍后回填'
        自身.source=source
        自身.binding=binding
        自身.disposeScope=None


class 绑定会话:
    '一份会话的快照、开着的回合和按目标的源'
    def __init__(自身,上下文:上下文,源:object,组装器:会话节点组装器):
        '先换成当前窗，再订阅后续变化。快照与回合变化用 context 广播'
        自身.上下文=上下文
        自身.组装器=组装器
        自身.视图存储=组装器
        自身.快照=自身.当前快照()
        自身.回合=组装器.openTurn()
        自身.目标源={}
        自身.修订=-1
        自身.帧=None
        自身.待激活=set()
        自身.激活已排=False
        自身.已拆=False
        自身.替换(源.读快照())
        def 接受():
            '事件窗变了就收'
            自身.收下(源.读快照())
        自身.拆源=源.订(接受)
        #界面会话的日志监听是懒挂的，第一次有人订它才真正开始听 session/event；
        #派发 session/view-invalidated 靠的就是它，所以这一条空订阅不能省
        自身.拆会话=源.session.订(绑定会话.空监听)

    def 读快照(自身)->对话快照:
        '当前对话快照'
        return 自身.快照

    def 订快照(自身,监听:可调用)->可调用:
        '把 conversation/session-changed 转成无参回调'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听('conversation/session-changed',变化)

    def 换快照(自身,快照:对话快照):
        '换一份对话快照并广播'
        自身.快照=快照
        自身.上下文.广播('conversation/session-changed')

    def 读回合(自身)->object|None:
        '当前开着的回合号'
        return 自身.回合

    def 换回合(自身,回合:object):
        '换开着的回合并广播'
        自身.回合=回合
        自身.上下文.广播('conversation/open-turn-changed')

    def target(自身,目标:str)->目标快照源:
        '第一次取用时激活目标。订仍然当场激活，留给还在按读订取数的调用方'
        已有=自身.目标源.get(目标)
        if 已有 is not None:
            return 已有
        def 取()->object:
            '读这个目标的快照'
            return 自身.视图存储.get(目标)
        def 订(监听:可调用)->可调用:
            '订阅整份快照，并激活目标'
            退=自身.订快照(监听)
            自身.activate(目标)
            return 退
        源=目标快照源(取快照=取,订=订)
        自身.目标源[目标]=源
        自身.安排激活(目标)
        return 源

    def 安排激活(自身,目标:str):
        '取用即激活。放到微任务，免得在渲染中途广播'
        自身.待激活.add(目标)
        if 自身.激活已排:
            return
        自身.激活已排=True

        def 跑():
            '把攒下的目标一次激活'
            自身.激活已排=False
            if 自身.已拆:
                return
            待=tuple(自身.待激活)
            自身.待激活.clear()
            for 名 in 待:
                自身.activate(名)
        线程调度器.排微任务(跑)

    def activate(自身,目标:str):
        '激活后发布快照和回合'
        if 自身.组装器.activateTarget(目标):
            自身.换快照(自身.当前快照())
        自身.换回合(自身.组装器.openTurn())

    def rebuild(自身):
        '注册表变了就重建'
        自身.发布(自身.组装器.rebuildRegistry())

    def dispose(自身):
        '拆掉帧、事件订阅与界面会话的常驻监听'
        自身.已拆=True
        自身.待激活.clear()
        自身.取消帧()
        if 自身.拆源 is not None:
            自身.拆源()
        if 自身.拆会话 is not None:
            自身.拆会话()
            自身.拆会话=None

    def 替换(自身,窗:dict):
        '整窗替换'
        自身.修订=窗['revision']
        自身.发布(自身.组装器.replaceWindow(窗['entries'],窗['hasMore']))

    def 收下(自身,窗:dict):
        '按变更种类追加、前置或结算'
        if 窗['revision']==自身.修订:
            return
        变更=窗['change']
        if 窗['revision']!=自身.修订+1 or 变更['kind']=='replace':
            自身.替换(窗)
            return
        自身.修订=窗['revision']
        种类=变更['kind']
        if 种类=='prepend':
            自身.发布(自身.组装器.prepend(变更['entries'],窗['hasMore']))
        elif 种类=='append':
            发布='none'
            for 事件 in 变更['entries']:
                下一=自身.组装器.append(事件)
                if 下一=='immediate' or 发布=='none':
                    发布=下一
            自身.发布(发布)
        elif 种类=='settle-assistant':
            自身.发布(自身.组装器.settleAssistant(变更['attemptId'],变更.get('entry')))

    def 发布(自身,节奏:str):
        '立即发布，或隔一小段时间再刷高频流'
        if 节奏=='none':
            return
        if 节奏=='animation-frame':
            if 自身.帧 is not None:
                return
            def 到点():
                '合并窗口结束，刷出这一批'
                自身.帧=None
                自身.刷出()
            自身.帧=线程调度器.排期(帧合并毫秒,到点)
            return
        自身.取消帧()
        自身.刷出()

    def 取消帧(自身):
        '丢掉还没到点的合并窗口'
        if 自身.帧 is not None:
            自身.帧()
        自身.帧=None

    def 刷出(自身):
        '组装器说有变化才换快照'
        if 自身.组装器.flush():
            自身.换快照(自身.当前快照())
        自身.换回合(自身.组装器.openTurn())

    def 当前快照(自身)->对话快照:
        '视图存储和活动目标'
        return 对话快照(
            视图面=自身.视图存储,
            活动目标=tuple(自身.组装器.activityTargets()),
        )

    @staticmethod
    def 空监听():
        '空的快照回调。订它的目的不是听快照，而是让这份会话的日志监听被挂上'
        return None


class 界面会话(服务):
    '根服务。登记表和每份会话的绑定都在这里'
    提供服务名='uiConversation'
    def __init__(自身,上下文:上下文,会话面:会话存储):
        '建注册表、用户文本和图像缓存'
        super().__init__(上下文,'uiConversation')
        自身.sessions=会话面
        自身.events=会话事件注册表(上下文)
        自身.views=会话视图注册表(上下文)
        自身.groups=会话组注册表(上下文,自身.views)
        自身.userText=用户文本注册表(上下文)
        自身.图像=既往图像缓存(上下文,会话面)
        自身.绑定=带值弱映射()
        已排队=False
        def 重建():
            '每份绑定重建一次'
            for 记录 in 自身.绑定.values:
                记录.binding.rebuild()
        def 安排():
            '合并到一个微任务'
            nonlocal 已排队
            if 已排队:
                return
            已排队=True
            def 跑():
                '微任务里重建'
                nonlocal 已排队
                已排队=False
                重建()
            线程调度器.排微任务(跑)
        def 挂上():
            '三份注册表一起拆'
            def 定义变了(*_忽略:object):
                '任一注册表变了都重建'
                安排()
            拆定义=上下文.监听('conversation/definitions-changed',定义变了)
            def 拆():
                '拆订阅并丢掉绑定'
                拆定义()
                for 记录 in list(自身.绑定.values):
                    自身.丢掉(记录,True)
            return 拆
        上下文.effect(挂上,'ui-conversation assembly')

    def binding(自身,来源:object)->绑定会话:
        '按绑定或会话标识取稳定的会话绑定'
        if isinstance(来源,str):
            会话标识=来源
            主人=自身.sessions.binding(来源)
        else:
            会话标识=来源.sessionId
            主人=来源
        if 主人 is None:
            raise 对话错误('uiConversation.binding: unknown session "'+str(会话标识)+'"')
        if 自身.sessions.binding(会话标识) is not 主人:
            raise 对话错误('uiConversation.binding: inactive session "'+str(会话标识)+'"')
        当前=自身.绑定.get(主人)
        if 当前 is not None:
            return 当前.binding
        绑定=绑定会话(自身.上下文,主人.eventSource,会话节点组装器(自身.events,自身.views,自身.groups))
        记录=绑定记录(source=主人,binding=绑定)
        自身.绑定.set(主人,记录)
        def 挂范围():
            '作用域结束时丢掉，但不重复拆作用域'
            def 拆():
                '丢掉这份记录'
                自身.丢掉(记录,False)
            return 拆
        拆除=主人.ctx.effect(挂范围,'ui-conversation binding')
        def 拆范围():
            '幂等'
            if callable(拆除):
                拆除()
        记录.disposeScope=拆范围
        return 绑定

    def imageUrl(自身,会话标识:str,附件:dict)->str:
        '解析并缓存一张会话图片的地址'
        return 自身.图像.解析(会话标识,附件)

    def peekImageUrl(自身,会话标识:str,附件:dict)->str|None:
        '已经能显示的地址。不发起读取'
        return 自身.图像.窥视(会话标识,附件)

    def seedImageUrl(自身,会话标识:str,附件:dict,地址:str)->bool:
        '先用现成预览，再去读耐久字节'
        return 自身.图像.播种(会话标识,附件,地址)

    def inspectSystemPrompt(自身,先前:dict|None,事件:object)->dict|None:
        '系统消息或表面替换'
        return 检视系统提示(先前,事件)

    def inspectRequestPrompt(自身,先前:object,事件:object,系统:object)->dict:
        '对照上一份提示和当前系统提示解释请求头'
        return 请求检视工具.检视(先前,事件,系统)

    def 丢掉(自身,记录:绑定记录,释放范围:bool):
        '拆绑定。需要时再拆作用域 effect'
        if 自身.绑定.get(记录.source) is not 记录:
            return
        自身.绑定.delete(记录.source)
        记录.binding.dispose()
        if 释放范围:
            记录.disposeScope()
