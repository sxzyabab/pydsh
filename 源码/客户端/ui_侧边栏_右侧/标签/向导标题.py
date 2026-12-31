'向导签的标题：罗盘加上类型的字'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span,text
lazy from pywebbridge.元素.SVG import svg
lazy from ...ui_基础界面组件 import path
lazy from ...ui_基础界面组件 import 组件
lazy from ..状态.存储 import 页签变了
lazy from .向导.样式_向导体 import 样式模块,所有样式

__all__=[
    '罗盘字形','立方字形','向导标题','向导标题规格','读向导标题规格',
    '样式模块','所有样式',
]


class 罗盘字形(svg):
    '圆环和指向东北的针。颜色跟 currentColor'

    def __init__(自身,尺寸:int=16,类名:str|None=None):
        '尺寸决定图形大小。类名给出时接上模块样式'
        属性={
            'width':str(尺寸),
            'height':str(尺寸),
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
        }
        if 类名:
            属性['class']=类名
            属性['data-dsh-css']=样式模块
        super().__init__(属性,
            path({'d':'M8 14C11.3137 14 14 11.3137 14 8C14 4.68629 11.3137 2 8 2C4.68629 2 2 4.68629 2 8C2 11.3137 4.68629 14 8 14Z','stroke':'currentColor'}),
            path({'d':'M10.6101 5.39014L8.99014 8.99014L5.39014 10.6101L7.01014 7.01014L10.6101 5.39014Z','fill':'currentColor'}),
        )


class 立方字形(svg):
    '等轴方块。没有自己图标的入口用它'

    def __init__(自身,尺寸:int=16,类名:str|None=None):
        '尺寸决定图形大小。类名给出时接上模块样式'
        属性={
            'width':str(尺寸),
            'height':str(尺寸),
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
        }
        if 类名:
            属性['class']=类名
            属性['data-dsh-css']=样式模块
        super().__init__(属性,
            path({'d':'M7.99998 2.5L12.9 5.2V10.8L7.99998 13.5L3.09998 10.8V5.2L7.99998 2.5Z','stroke':'currentColor','strokeLinejoin':'round'}),
            path({'d':'M3.09998 5.19995L7.99998 7.89995M7.99998 7.89995L12.9 5.19995M7.99998 7.89995V13.5','stroke':'currentColor','strokeLinecap':'round','strokeLinejoin':'round'}),
        )


@数据类(frozen=True)
class 向导标题规格:
    '标签页标题这一轮的字。读不出标题时是空串'
    标题:str=''


def 读向导标题规格(属性:object)->向导标题规格:
    '外部协议只在这里读一次。页签里没有 title 时标题是空串。'
    if type(属性) is not dict:
        raise TypeError('向导标题份额必须是 dict')
    标题=''
    信息=属性['页签'].读()
    if type(信息) is dict:
        签=信息.get('tab')
        if type(签) is dict and 签.get('title'):
            标题=str(签['title'])
    return 向导标题规格(标题=标题)


class 向导标题(组件):
    '标签页上的罗盘和标题字'
    __样式表__=所有样式
    必需份额=('页签',)
    __监听事件__=(页签变了,)#这张签的信息变了就重算

    def 渲染(自身)->object:
        '罗盘和这张签的标题字。文字走文本节点，不当 html 解释'
        规格=读向导标题规格(自身.属性)
        return span({},
            罗盘字形(16,'titleIcon'),
            text(规格.标题),
        )
