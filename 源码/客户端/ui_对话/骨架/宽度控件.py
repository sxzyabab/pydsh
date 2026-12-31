'主会话的宽度轴：两根拖动手柄与宽度偏好'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 组件
lazy from .样式_会话根 import 样式模块 as 会话样式

__all__=[
    '会话宽度控件','宽度规格','宽度工具',
    '宽度偏好键',
]

#这一支的份额由会话体每轮重算，阶段变了本件自己取
会话变了='session/view-invalidated'#界面会话广播
对话变了='conversation/session-changed'#对话绑定广播

宽度偏好键='dsh.conversation.contentWidth'
内容下限=640
边缘预算=176
内容区选择器='[data-conversation-content]'


@数据类(frozen=True)
class 宽度规格:
    '阶段不是 active 时不画手柄。'
    阶段:object


class 宽度工具:
    '宽度份额、偏好与夹取的纯操作'

    @staticmethod
    def 读规格(属性:dict)->宽度规格:
        '''外部份额只在这里读一次。
        phase 缺席时按没有阶段处理，手柄不画。'''
        return 宽度规格(阶段=属性['phase'] if 'phase' in 属性 else None)

    @staticmethod
    def 读偏好(能力:object)->float|None:
        '读出合法的像素偏好。没有或坏了就是 None'
        原始=能力.读存储(宽度偏好键)
        if 原始 is None:
            return None
        try:
            值=float(原始)
        except ValueError:
            return None
        if 值!=值 or 值<=0:
            return None
        return 值

    @staticmethod
    def 解析内容宽度(列宽:int|float,偏好:float|None)->int|float:
        '列宽夹住偏好。没有偏好时用列宽的 64%，落在 680 到 920'
        上限=max(内容下限,列宽-边缘预算)
        if 偏好 is not None:
            return min(max(偏好,内容下限),上限)
        return max(680,min(列宽*0.64,920))


class 会话宽度控件(组件):
    '松手才写宽度偏好。'
    需要页面能力=True#宽度偏好与拖动监听都走页面能力的窄门面
    __监听事件__=(会话变了,对话变了)#阶段变了手柄自己重画

    def __init__(自身,属性:dict):
        '拖动侧、基准与指针标识留在实例上'
        super().__init__(属性)
        自身.拖着=None
        自身.拖指针=None
        自身.基准=0.0
        自身.起点=0
        自身.摘拖动=None

    def 渲染(自身)->object:
        '活动阶段才画两根手柄，包在一个不占布局的根里'
        规格=宽度工具.读规格(自身.属性)
        if 规格.阶段!='active':
            return div({'style':'display:contents'})
        return div({'style':'display:contents'},
            自身.计算手柄('left'),
            自身.计算手柄('right'),
        )

    def 计算手柄(自身,侧:str)->object:
        '一侧的手柄。移动与松开由文档上的监听接住，事件按侧分开'
        return div({
            'class':'widthHandle',
            'data-dsh-css':会话样式,
            'data-side':侧,
            'data-width-handle':侧,
            'data-dragging':'true' if 自身.拖着==侧 else None,
            '指针按下时':自身.计算按下回调(侧),
        },样式={'触摸动作':'none'})

    def 取内容根(自身)->object|None:
        '会话内容根。从手柄所在的根往上找最近的那一层，多份会话并存时不会串到别人'
        if 自身.根 == None:
            return None
        return 自身.根.closest(内容区选择器)

    def 当前宽度(自身,容器:object)->int|float:
        '当前显示宽度夹住偏好后的内容宽'
        return 宽度工具.解析内容宽度(容器.offsetWidth,宽度工具.读偏好(自身.属性['页面能力']))

    def 向外宽度(自身,侧:str,指针横坐标:int|float)->float:
        '右拖加宽，左拖反向，两侧各算一份'
        差=指针横坐标-自身.起点
        if 侧=='left':
            差=-差
        return 自身.基准+差*2

    def 发布宽度(自身,容器:object):
        '把这一轮的列宽夹住偏好后写到会话内容根上的变量'
        偏好=宽度工具.读偏好(自身.属性['页面能力'])
        if 偏好 is not None:
            容器.style.setProperty(
                '--dsh-chat-user-width',str(宽度工具.解析内容宽度(容器.offsetWidth,偏好))+'px')

    def 计算按下回调(自身,侧:str)->可调用:
        '主键按下后记下起点与当前宽度，并把这笔拖动的文档监听挂上'
        def 按下(事件:object):
            '按下这一侧的手柄'
            if 事件.button!=0 or 自身.拖着 is not None:
                return
            容器=自身.取内容根()
            if 容器 is None:
                return
            事件.preventDefault()
            自身.拖着=侧
            自身.拖指针=事件.pointerId
            自身.起点=事件.clientX
            自身.基准=自身.当前宽度(容器)
            自身.摘拖动=自身.听拖动(侧,容器)
            自身.刷新()
        return 按下

    def 听拖动(自身,侧:str,容器:object)->可调用:
        '页面上听移动、松开与取消。不在手柄上捕获指针。'
        能力=自身.属性['页面能力']

        def 移动(事件:object):
            '这一根指针在移动时只改变量，不写存储'
            if 自身.拖着!=侧 or 事件.pointerId!=自身.拖指针:
                return
            值=宽度工具.解析内容宽度(容器.offsetWidth,自身.向外宽度(侧,事件.clientX))
            容器.style.setProperty('--dsh-chat-user-width',str(值)+'px')

        def 松开(事件:object):
            '松手时只有真正拖过才写偏好'
            if 事件.pointerId!=自身.拖指针:
                return
            收尾()
            if 事件.clientX!=自身.起点:
                值=宽度工具.解析内容宽度(容器.offsetWidth,自身.向外宽度(侧,事件.clientX))
                能力.写存储(宽度偏好键,str(值))
            自身.发布宽度(容器)

        def 取消(事件:object):
            '这一笔被取消就不写偏好，交给发布恢复'
            if 事件.pointerId!=自身.拖指针:
                return
            收尾()
            自身.发布宽度(容器)

        能力.监听页面事件('pointermove',移动)
        能力.监听页面事件('pointerup',松开)
        能力.监听页面事件('pointercancel',取消)
        已摘=[False]

        def 收尾():
            '摘下三个页面监听并让手柄回到未拖动态'
            if 已摘[0]:
                return
            已摘[0]=True
            自身.拖着=None
            自身.拖指针=None
            自身.摘拖动=None
            能力.摘页面事件('pointermove',移动)
            能力.摘页面事件('pointerup',松开)
            能力.摘页面事件('pointercancel',取消)
            自身.刷新()

        return 收尾

    def 拆除(自身):
        '还在拖就先摘下文档监听，再走基类'
        if 自身.摘拖动 is not None:
            自身.摘拖动()
            自身.摘拖动=None
        super().拆除()

