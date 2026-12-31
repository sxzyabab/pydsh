'上下文仪表的环与百分比'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,span,text
lazy from ...ui_基础界面组件 import circle,svg
lazy from ...ui_基础界面组件 import 摆位规格,锚名工具
lazy from ...ui_基础界面组件 import 组件
lazy from .上下文占用 import 上下文占用
lazy from ..骨架.样式_上下文仪表 import 样式模块,所有样式

__all__=['上下文仪表','所有样式']

半径=5.5
周长=2*3.141592653589793*半径
投影变了='session/projections-invalidated'#投影集合广播
面板摆位=摆位规格(锚点侧='top',对齐='start',间隙=8,边距=12)


class 令牌文本工具:
    '令牌数的可读写法'

    @staticmethod
    def 格式化(值:int|float)->str:
        '小于一千原样。更大用 K 或 M'
        def 缩放(候选:int|float)->str:
            '一百以上取整，否则保留一位'
            if 候选>=100:
                return str(round(候选))
            return str(round(候选*10)/10)
        if 值<1000:
            return str(值)
        if 值<1000000:
            return 缩放(值/1000)+'K'
        return 缩放(值/1000000)+'M'


class 上下文仪表(组件):
    '环和百分比。点开后列出已用令牌和窗口。'
    __样式表__=所有样式
    必需份额=('投影',)
    __监听事件__=(投影变了,)#上下文压力变了就换这一棵

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记开合与这一份的锚名'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.开=False
        自身.锚名=锚名工具.新锚名('context-meter')

    def 渲染(自身)->object:
        '触发钮与开着的面板。没有占用时只留一个藏起来的壳'
        占用=自身.读占用()
        属性={'class':'root','data-dsh-css':样式模块}
        if 占用 is None:
            属性['hidden']=True
            return span(属性)
        #环按已用百分比画弧，钮上写这个比例
        读数=str(占用.百分比)+'%'
        弧长=str(周长*占用.百分比/100)+' '+str(周长)
        钮=button({
            'type':'button',
            'class':'trigger',
            'data-dsh-css':样式模块,
            'aria-haspopup':'dialog',
            'aria-label':'上下文已用 '+读数,
            'aria-expanded':'true' if 自身.开 else 'false',
            '被点击时':自身.切换,
        },svg({
            'viewBox':'0 0 14 14',
            'width':'14',
            'height':'14',
            'aria-hidden':'true',
        },circle({
            'class':'track',
            'data-dsh-css':样式模块,
            'cx':'7',
            'cy':'7',
            'r':str(半径),
        }),circle({
            'class':'fill',
            'data-dsh-css':样式模块,
            'cx':'7',
            'cy':'7',
            'r':str(半径),
            'transform':'rotate(-90 7 7)',
            'stroke-dasharray':弧长,
        })),span({},text(读数)))
        钮.样式['锚点名称']=自身.锚名
        子=[钮]
        #点开后在锚点旁写出已用令牌和窗口
        if 自身.开:
            数字文=('~'+令牌文本工具.格式化(占用.已用令牌)
                +' / '+令牌文本工具.格式化(占用.窗口令牌))
            子.append(div({
                'class':'panel',
                'data-dsh-css':样式模块,
                'role':'dialog',
                'aria-label':'上下文已用',
            },div({'class':'header','data-dsh-css':样式模块},
                span({'class':'headline','data-dsh-css':样式模块},'上下文已用 '),
                span({'class':'percent','data-dsh-css':样式模块},读数),
                span({'class':'figures','data-dsh-css':样式模块},数字文),
            ),样式=面板摆位.定位样式(自身.锚名)))
        return span(属性,*子)

    def 读占用(自身)->上下文占用|None:
        '压力或容量还没有就没有占用'
        投影=自身.属性.get('投影')
        if 投影 is None:
            return None
        return 上下文占用.从原始(投影.面('contextPressure').取快照())

    def 切换(自身,事件:object=None):
        '打开或关上分解面板'
        自身.开=not 自身.开
        自身.刷新()
