'双击停靠标签页就地改名'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import input,span,text
lazy from pywebbridge.元素.SVG import svg
lazy from ..ui_基础界面组件 import path
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_侧边栏_右侧 import 页签变了
lazy from .终端视图.模型 import 终端状态变了
lazy from .样式_终端标题 import 样式模块,所有样式

__all__=[
    '终端标题','终端标题规格',
    '样式模块','所有样式',
]


################################ 份额 ################################

@数据类(frozen=True)
class 终端标题规格:
    '一枚终端标题的只读形状。渲染只读这里'
    标题:str=''
    标识:str=''
    模型:object=None


################################ 标签页 ################################

class 标题折角字形(svg):
    '标签页前的终端折角字形'

    def __init__(自身):
        super().__init__({
            'width':'16',
            'height':'16',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
            'data-dsh-css':样式模块,
        },
            path({'d':'M3 4L7 8L3 12','stroke':'currentColor'}),
            path({'d':'M9 12H13','stroke':'currentColor'}),
        )


class 标题输入框(input):
    '改名用的单行框。回车提交、Escape 取消、失焦提交'

    def __init__(自身,编辑文:str,输入回调:可调用,按键回调:可调用,失焦回调:可调用):
        super().__init__({
            'class':'editor',
            'data-dsh-css':样式模块,
            'data-terminal-title-edit':'',
            'type':'text',
            'aria-label':'终端名称',
            'value':编辑文,
            '输入中时':输入回调,
            '键按下时':按键回调,
            '失焦时':失焦回调,
        })


class 终端标题(组件):
    '双击停靠标签页就地改名。编辑态写在描述里，输入框随整棵重建'
    __样式表__=所有样式
    必需份额=('页签','终端视图')
    __监听事件__=(页签变了,终端状态变了)#页签标题与终端状态都要重读

    def __init__(自身,属性:dict):
        '改名状态留在实例上'
        super().__init__(属性)
        自身.编辑中=False
        自身.已取消=False
        自身.编辑文=''
        自身.规格=None
        自身.规格源=None

    def 取规格(自身)->终端标题规格:
        '份额整份换过才重读'
        if 自身.规格源 is 自身.属性:
            return 自身.规格
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('终端标题份额必须是 dict')
        if '页签' not in 属性 or 属性['页签'] is None:
            raise ValueError('终端标题缺少 页签')
        if '终端视图' not in 属性 or 属性['终端视图'] is None:
            raise ValueError('终端标题缺少 终端视图')
        签=属性['页签'].读()['tab']
        标识=str(签['id'])
        模型=属性['终端视图'](标识)
        快照=模型.读状态()
        标题=None
        if 快照 is not None:
            信息=快照.get('info')
            if 信息 is not None and 信息.get('title') is not None:
                标题=信息['title']
            elif 快照.get('title') is not None:
                标题=快照['title']
        if 标题 is None or 标题=='':
            标题=签['title']
        if 标题 is None:
            标题=''
        自身.规格=终端标题规格(
            标题=str(标题),
            标识=标识,
            模型=模型,
        )
        自身.规格源=自身.属性
        return 自身.规格

    def 渲染(自身)->object:
        '编辑中只画输入框，否则画字形与标题'
        规格=自身.取规格()
        if 自身.编辑中 is not True:
            自身.编辑文=规格.标题
            return span({'style':'display:contents'},
                标题折角字形(),
                span({
                    'class':'label',
                    'data-dsh-css':样式模块,
                    '被双击时':自身.双击改名,
                },text(规格.标题)),
            )
        return span({'style':'display:contents'},
            标题输入框(自身.编辑文,自身.编辑输入,自身.编辑按键,自身.编辑失焦))

    def 双击改名(自身,事件:object=None):
        '双击开始改名，不让这一下继续冒到页签'
        if 事件 != None:
            事件.preventDefault()
            事件.stopPropagation()
        自身.开始编辑()

    def 开始编辑(自身):
        '换成输入框。焦点交给用户自己点进去，组件取不到真节点'
        if 自身.编辑中:
            return
        自身.编辑中=True
        自身.已取消=False
        自身.编辑文=自身.取规格().标题
        自身.刷新()

    def 编辑输入(自身,事件:object):
        '只记下输入框里的字，不重画'
        自身.编辑文=事件.currentTarget.value

    def 编辑按键(自身,事件:object):
        '回车提交，Esc 取消。其余按键不冒泡'
        事件.stopPropagation()
        if 事件.key=='Escape':
            事件.preventDefault()
            自身.已取消=True
            自身.提交改名()
        elif 事件.key=='Enter':
            事件.preventDefault()
            自身.提交改名()

    def 编辑失焦(自身,事件:object=None):
        '失焦即提交'
        if 自身.编辑中 is not True:
            return
        自身.提交改名()

    def 提交改名(自身):
        '空名或取消就回到原标签页。否则交给模型'
        if 自身.编辑中 is not True:
            return
        自身.编辑中=False
        取消=自身.已取消
        名=自身.编辑文.strip()
        if 取消 is not True and 名!='':
            模型=自身.取规格().模型
            try:
                模型.重命名(名)
            except Exception:
                自身.刷新()
                return
        自身.刷新()
