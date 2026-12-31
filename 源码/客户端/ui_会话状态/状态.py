'会话状态表：运行、待处理，以及宿主确认过的未读提醒'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from pywebbridge.异常 import 桥接服务异常#上一页断开后它的监听摘不了
lazy from ..ui_渲染器 import 挂载工具
lazy from ..ui_入口 import 页面拆除时执行
lazy from .模型 import 阅读模型
lazy from .确认 import 确认工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话存储
    from ..ui_入口 import 页面
    from .服务 import 会话状态服务

__all__=['界面会话状态']


@数据类(frozen=True)
class 可见页项:
    '一页，以及摘掉它的可见性和焦点监听'
    页面:object
    拆除:object


class 界面会话状态(服务):
    'uiSession.sessionStatus。完成提醒来自宿主阅读记录，不来自本页自己记的未读'
    def __init__(自身,上下文:上下文,会话面:会话存储,读待处理:可调用,宿主阅读:会话状态服务):
        '记下列表、待处理读法、宿主阅读记录与阅读模型，并开始投影'
        super().__init__(上下文,'uiSession.sessionStatus')
        自身.上下文=上下文
        自身.会话面=会话面
        自身.读待处理=读待处理
        自身.运行态={}
        自身.状态快照={}
        自身.可见页=[]#任一页可见且聚焦就算主视图可见
        自身.看见的绑定=None
        自身.看见的打开=None
        def 空退订():
            '还没有主视图订阅'
            return None
        自身.退看见=空退订
        自身.阅读=阅读模型(上下文,宿主阅读.mark)
        自身.reading=自身.阅读
        def 读就绪()->bool:
            '当前基线是否已经到达'
            return 自身.阅读.读快照().就绪
        def 订就绪(监听:可调用)->可调用:
            '基线就绪变化'
            def 变化(*_忽略:object):
                '广播不带载荷，转成无参回调'
                监听()
            return 上下文.监听('session-status/reading-changed',变化)
        自身.读阅读就绪=读就绪
        自身.订阅读就绪=订就绪
        def 页面到了(页面:页面):
            '每一页到达都记下，可见性和焦点从这些页里合并'
            自身.挂可见(页面)
            自身.发布状态()
        挂载工具.挂接上页面(上下文,页面到了,'ui-session-status: 状态钩子')
        def 页面走了(页面:页面):
            '这一页注销：摘掉它的监听。断开时监听随连接消失'
            for 项 in list(自身.可见页):
                if 项.页面 is 页面:
                    自身.可见页.remove(项)
                    try:
                        项.拆除()
                    except 桥接服务异常:
                        pass
        def 订离开()->可调用:
            '注销时清理'
            return 页面拆除时执行(页面走了)
        上下文.副作用(订离开,'ui-session-status: page lifetimes')
        def 寿命()->可调用:
            '列表、运行事件、待处理和阅读记录一起投影'
            def 列表变了():
                '列表变化后对齐运行态'
                自身.协调状态()
            def 运行事件(会话标识:str,运行中:bool):
                '本进程里的 api-session/status，不经过连接'
                自身.观察运行态(会话标识,运行中)
            def 投影(*_忽略:object):
                '待处理或阅读记录变了就重发状态表'
                自身.发布状态()
            退列表=会话面.list.订(列表变了)
            退运行=上下文.监听('api-session/status',运行事件)
            退待处理=上下文.监听('ui-session/pending-changed',投影)
            退阅读=上下文.监听('session-status/reading-changed',投影)
            自身.协调状态()
            def 拆():
                '卸下订阅、主视图和每一页的可见性监听'
                退列表()
                退运行()
                退待处理()
                退阅读()
                自身.退看见()
                for 项 in 自身.可见页:
                    项.拆除()
                自身.可见页=[]
            return 拆
        上下文.副作用(寿命,'session-status: Session status table')

    def 挂可见(自身,页面:页面):
        '可见性和焦点变化会改变主视图要不要藏起未读。每一页各挂一份'
        for 项 in 自身.可见页:
            if 项.页面 is 页面:
                return
        窗口=页面.窗口
        文档=窗口.document
        def 变了(_事件:object|None=None):
            '页面可见性或焦点变了'
            自身.发布状态()
        文档.addEventListener('visibilitychange',变了)
        窗口.addEventListener('focus',变了)
        窗口.addEventListener('blur',变了)
        def 拆():
            '卸下这三项'
            文档.removeEventListener('visibilitychange',变了)
            窗口.removeEventListener('focus',变了)
            窗口.removeEventListener('blur',变了)
        自身.可见页.append(可见页项(页面=页面,拆除=拆))

    def 读状态(自身)->dict:
        '状态表引用只在有字段变化时更换'
        return 自身.状态快照

    def 订状态(自身,监听:可调用)->可调用:
        '把 ui-session-status/changed 转成无参回调，交回退订'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听('ui-session-status/changed',变化)

    def mark(自身,会话标识:str,未读:bool):
        '按界面已知的最近结束回合标记已读或未读'
        自身.阅读.标记(会话标识,未读)

    def 观察运行态(自身,会话标识:str,运行中:bool):
        '记下运行态并重发'
        自身.运行态[会话标识]=运行中
        自身.发布状态()

    def 协调状态(自身):
        '按列表对齐运行态。不在 ids 里的目录行不建立运行态'
        列表=自身.会话面.list.取快照()
        在场=set(列表['byId'].keys())
        for 标识 in 列表['ids']:
            行=列表['byId'][标识]
            先前=自身.运行态[标识] if 标识 in 自身.运行态 else None
            if 先前 is None:
                自身.运行态[标识]=行['running']
            elif 先前!=行['running']:
                自身.观察运行态(标识,行['running'])
        if 列表['phase']=='ready':
            for 标识 in list(自身.运行态.keys()):
                if 标识 in 在场:
                    continue
                del 自身.运行态[标识]
        自身.跟上主视图(列表)
        自身.发布状态()

    def 跟上主视图(自身,列表:dict):
        '主视图正留着的那个会话，打开时不闪未读'
        标识=None
        for 行 in 列表['byId'].values():
            保留=行.get('retainedBy') if isinstance(行.get('retainedBy'),dict) else {}
            主=保留.get('mainView')
            if 主 is None:
                主=0
            if 主>0:
                标识=行.get('id')
                break
        绑定=None if 标识 is None else 自身.会话面.binding(标识)
        if 绑定 is 自身.看见的绑定:
            return
        自身.退看见()
        自身.看见的绑定=绑定
        自身.看见的打开=确认工具.打开状态(绑定.session) if 绑定 is not None else None
        订=getattr(绑定.session,'订',None) if 绑定 is not None else None
        if 订 is None:
            def 空退订():
                '这份界面会话没有打开状态订阅'
                return None
            自身.退看见=空退订
            return
        def 打开变了():
            '只有打开状态会影响这张表'
            打开=确认工具.打开状态(绑定.session)
            if 打开==自身.看见的打开:
                return
            自身.看见的打开=打开
            自身.发布状态()
        自身.退看见=订(打开变了)

    def 视图可见(自身)->bool:
        '任一页可见且聚焦就算主视图可见。已断开的页跳过'
        for 项 in 自身.可见页:
            窗口=项.页面.窗口
            try:
                if 窗口.document.visibilityState=='visible' and 窗口.document.hasFocus():
                    return True
            except 桥接服务异常:
                continue
        return False

    def 发布状态(自身):
        '列表、运行、待处理和阅读记录合成一张表。内容相同则不通知'
        待处理=自身.读待处理()
        if not isinstance(待处理,dict):
            待处理={}
        阅读=自身.阅读.读快照().记录
        列表=自身.会话面.list.取快照()
        #这一页可见且主视图正打开时，那个会话不记完成未读
        看见=None
        if 自身.视图可见() and 自身.看见的打开=='open' and 自身.看见的绑定 is not None:
            看见=自身.看见的绑定.sessionId
        标识序={}
        for 标识 in 列表['byId'].keys():
            标识序[标识]=None
        for 标识 in 自身.运行态.keys():
            标识序[标识]=None
        for 标识 in 待处理.keys():
            标识序[标识]=None
        for 标识 in 阅读.keys():
            标识序[标识]=None
        下一={}
        for 标识 in 标识序:
            记录=阅读.get(标识)
            未读=isinstance(记录,dict) and (记录['manualUnread'] or (标识!=看见 and 记录['completedTurn']>记录['readTurn']))
            下一[标识]={
                'running':自身.运行态[标识] if 标识 in 自身.运行态 else None,
                'pendingInteraction':待处理.get(标识),
                'completionUnread':未读 is True,
                'completionFailed':未读 is True and 记录['failed'] is True,
            }
        左=自身.状态快照
        右=下一
        相同=True
        if len(左)!=len(右):
            相同=False
        else:
            for 标识,状态 in 左.items():
                候选=右.get(标识)
                if 候选 is None:
                    相同=False
                    break
                if 候选['running']!=状态['running']:
                    相同=False
                    break
                if 候选['pendingInteraction'] is not 状态['pendingInteraction']:
                    相同=False
                    break
                if 候选['completionUnread']!=状态['completionUnread']:
                    相同=False
                    break
                if 候选['completionFailed']!=状态['completionFailed']:
                    相同=False
                    break
        if 相同:
            return
        自身.状态快照=下一
        自身.上下文.广播('ui-session-status/changed')
