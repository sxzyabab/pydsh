'繁忙时 Enter 与发送钮的行为偏好'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,span,text
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 摆位规格,锚名工具
lazy from .样式_回车行为行 import 样式模块,所有样式

__all__=['回车行为行','所有样式']

提交变了='conversation/busy-enter-changed'#提交策略广播
菜单摆位=摆位规格(锚点侧='bottom',对齐='end',间隙=4)


class 回车行为行(组件):
    '繁忙时 Enter 和发送按钮走排队还是插话'
    __样式表__=所有样式
    必需份额=('提交',)
    __监听事件__=(提交变了,)#偏好变了就换这一行

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记开合与这一行的锚名'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.开=False
        自身.锚名=锚名工具.新锚名('enter-behavior')

    def 渲染(自身)->object:
        '左侧标题说明，右侧选择钮与开着的菜单列'
        行为=自身.读行为()
        当前='排队发送' if 行为=='queue' else '插话发送'
        钮=button({
            'type':'button',
            'class':'selector',
            'data-dsh-css':样式模块,
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 自身.开 else 'false',
            '被点击时':自身.切换,
        },text(当前),具名图标.下chevron14({'class':'chevron','data-dsh-css':样式模块}))
        钮.样式['锚点名称']=自身.锚名
        子=[div({'class':'rowText','data-dsh-css':样式模块},
            div({'class':'title','data-dsh-css':样式模块},'繁忙时的发送行为'),
            div({'class':'desc','data-dsh-css':样式模块},
                '智能体运行时 Enter 键和发送按钮的行为；Cmd/Ctrl+Enter 使用另一行为'),
        ),钮]
        if 自身.开:
            子.append(自身.计算菜单列(行为))
        return div({'class':'row','data-dsh-css':样式模块},*子)

    def 计算菜单列(自身,行为:str)->object:
        '两条候选。选中项用 aria-checked 标出，位置由 CSS 锚点贴着选择钮'
        条目=[]
        for 标识,标签 in (('queue','排队发送'),('steer','插话发送')):
            条目.append(button({
                'type':'button',
                'role':'menuitemradio',
                'class':'menuItem',
                'data-dsh-css':样式模块,
                'aria-checked':'true' if 行为==标识 else 'false',
                '被点击时':自身.选中(标识),
            },标签))
        return div({
            'class':'menu',
            'data-dsh-css':样式模块,
            'role':'menu',
            'aria-label':'繁忙时的发送行为',
        },*条目,样式=菜单摆位.定位样式(自身.锚名))

    def 读行为(自身)->str:
        '当前偏好。没有存储快照时按排队'
        行为=自身.属性['提交'].读快照()
        if 行为 is None:
            return 'queue'
        return 行为

    def 选中(自身,标识:str)->可调用:
        '写入忙碌回车并关上'
        def 点击_条目(事件:object=None):
            '这一项被点中'
            自身.开=False
            自身.属性['提交'].设置忙碌回车(标识)
            自身.刷新()
        return 点击_条目

    def 切换(自身,事件:object=None):
        '打开或关上行为菜单'
        自身.开=not 自身.开
        自身.刷新()
