'右栏根：每个还留着的会话一棵壳，只有前台那棵显示'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_布局 import 布局变了
lazy from ..约定.槽位 import 席名右栏会话
lazy from ..视图.会话视图集 import 视图变了
lazy from .样式_右侧侧栏 import 样式模块,所有样式

__all__=['右栏根','会话视图壳','样式模块','所有样式']


class 会话视图壳(组件):
    '这一会话的挂载和链槽在这里算'
    __样式表__=所有样式
    必需份额=('视图','可见')

    def __init__(自身,属性:dict):
        '只记份额与挂载拆除器'
        super().__init__(属性)
        自身.卸挂载=None

    def 活动(自身)->bool:
        '主列可见且这张视图是选中的'
        if 自身.属性['可见'] is not True:
            return False
        视图=自身.属性['视图']
        return 视图.get('selected') is True

    def 取份(自身,名称:str)->object:
        '份额里的一项，缺席为 None'
        if 名称 in 自身.属性:
            return 自身.属性[名称]
        return None

    def 计算内容(自身,视图:dict)->object:
        '链槽画出这一会话的面板，会话提供者给它这份绑定'
        if 自身.卸挂载 is None:
            挂载=自身.取份('mountView')
            if callable(挂载):
                引用=视图['reference'] if 'reference' in 视图 else None
                自身.卸挂载=挂载(引用)
        份额={
            'width':自身.取份('宽'),
            'autoFullscreen':自身.取份('自动全屏'),
            'active':自身.活动(),
            'retainTab':视图['retainTab'] if 'retainTab' in 视图 else None,
        }
        子=None
        画槽=自身.取份('renderSlot')
        if callable(画槽):
            子=画槽(席名右栏会话,份额)
        提供=自身.取份('会话提供')
        if callable(提供) is False:
            return 子
        引用=视图['reference'] if 'reference' in 视图 else None
        return 提供({'session':引用,'children':子})

    def 渲染(自身)->object:
        '这一会话的壳，内容由链槽与提供者决定'
        视图=自身.属性['视图']
        编号=视图.get('sessionId')
        会话='' if 编号 is None else str(编号)
        内容=自身.计算内容(视图)
        return 会话视图根(会话,自身.活动(),内容)

    def 拆除(自身):
        '先卸挂载，再走基类'
        if 自身.卸挂载 is not None:
            自身.卸挂载()
            自身.卸挂载=None
        super().拆除()


class 右栏根(组件):
    '主列是对话时显示选中的会话，后台还有正文的会话留在树上'
    必需份额=('视图集','布局','mountView')
    __监听事件__=(视图变了,布局变了)#视图或主面板变了就重排

    def __init__(自身,属性:dict):
        '只记份额与这一轮的视图名单'
        super().__init__(属性)
        自身.视图列=()

    def 读视图(自身)->tuple:
        '主列可见与这一轮的视图名单'
        可见=自身.属性['布局'].读活动面板标识() is None
        视图列=tuple(自身.属性['视图集'].读())
        return 可见,视图列

    def 取份(自身,名称:str)->object:
        '份额里的一项，缺席为 None'
        if 名称 in 自身.属性:
            return 自身.属性[名称]
        return None

    def 壳标识(自身,视图:dict)->str:
        '这一会话的壳标识'
        return '壳:'+str(视图['sessionId'])

    def 子组件(自身)->tuple:
        '每个视图一棵壳。走了的由渲染器拆'
        可见,自身.视图列=自身.读视图()
        声明=[]
        for 视图 in 自身.视图列:
            声明.append((自身.壳标识(视图),会话视图壳,{
                '视图':视图,
                '可见':可见,
                '宽':自身.取份('width'),
                '自动全屏':自身.取份('autoFullscreen'),
                'renderSlot':自身.取份('renderSlot'),
                'mountView':自身.取份('mountView'),
                '会话提供':自身.取份('SessionProvider'),
            }))
        return tuple(声明)

    def 渲染(自身)->object:
        '按视图顺序摆壳'
        坑列=[]
        for 视图 in 自身.视图列:
            坑=自身.取坑(自身.壳标识(视图))
            if 坑 != None:
                坑列.append(坑)
        return div({},*坑列)


class 会话视图根(div):
    '一个会话的包裹。可见性与会话号写在根上，内容由链槽交出'

    def __init__(自身,会话:str,活动:bool,内容:object):
        属性={
            'class':'session',
            'data-dsh-css':样式模块,
            'data-sidebar-right-session':会话,
            'hidden':活动 is False,
        }
        if 内容 is None:
            super().__init__(属性)
            return
        super().__init__(属性,内容)
