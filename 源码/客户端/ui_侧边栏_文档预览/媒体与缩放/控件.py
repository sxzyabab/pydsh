'缩放控件：适应宽度、档位与加减。菜单留在自己这棵描述里'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import math
lazy from pywebbridge.元素 import button,div,span
lazy from pywebbridge.元素.SVG import svg
lazy from ...ui_基础界面组件 import path
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 按钮
lazy from .类型 import 最大固定缩放,最小固定缩放,缩放步长,缩放选项
lazy from ..缩放.样式_控件 import 样式模块,所有样式

__all__=['缩放控件','步进缩放','缩放菜单','样式模块','所有样式']


def 步进缩放(缩放:float,方向:int)->float:
    '按固定步长加减，并夹在最小和最大之间'
    if 方向==-1:
        步=math.ceil(缩放/缩放步长)-1
    else:
        步=math.floor(缩放/缩放步长)+1
    值=步*缩放步长
    if 值>最大固定缩放:
        值=最大固定缩放
    if 值<最小固定缩放:
        值=最小固定缩放
    return 值


class 缩放控件(组件):
    '适应宽度、固定档位和加减。整棵描述每轮重算'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '记下菜单打开态、悬停与聚焦'
        super().__init__(属性)
        自身.开=False
        自身.悬停=False
        自身.聚焦=False

    def 显示值(自身)->object:
        '这一轮要显示的比例'
        return 自身.属性.get('zoom',1)

    def 减字形(自身)->object:
        '减号'
        return svg({
            'width':'14',
            'height':'14',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
            'stroke-width':'1.5',
        },path({
            'd':'M2 8h12',
            'fill':'none',
            'stroke':'currentColor',
        }))

    def 计算条目(自身,标签:dict)->list:
        '档位菜单的一行一项'
        条目=[{'id':'fit-width','label':标签['fitWidth']}]
        for 值 in 缩放选项:
            条目.append({'id':str(值),'label':标签['value'](值*100)})
        return 条目

    def 计算菜单(自身,标签:dict)->object|None:
        '打开时的档位列。选中态按这一轮比例算'
        if 自身.开 is not True:
            return None
        缩放=自身.显示值()
        行=[]
        for 项 in 自身.计算条目(标签):
            if 项['id']=='fit-width':
                选中=自身.属性.get('fitWidth') is True
            else:
                选中=float(项['id'])==缩放
            行.append(button({
                'type':'button',
                'class':'zoomMenuItem',
                'data-dsh-css':样式模块,
                'aria-pressed':'true' if 选中 else 'false',
                '被点击时':自身.绑定选中(项['id']),
            },项['label']))
        return 缩放菜单(行)

    def 渲染(自身)->object:
        '缩小、百分比与放大，菜单打开时接在后面'
        #按钮构造前先定文案、露出和比例
        标签=自身.属性['labels']
        可见=自身.属性.get('visible')
        缩放=自身.显示值()

        #缩到下限或放到上限时，对应按钮不可按
        子=[
            按钮([span({}),自身.减字形()],
                尺寸='sm',附加类='zoomButton',
                无障碍名=标签['out'],禁用=缩放<=最小固定缩放,
                按下=自身.点击_缩小按钮),
            button({
                'type':'button',
                'class':'percent',
                'aria-label':标签['menu'],
                'aria-expanded':'true' if 自身.开 else 'false',
                'data-dsh-css':样式模块,
                '被点击时':自身.点击_菜单按钮,
            },标签['value'](round(缩放*100)),具名图标.下chevron14({'size':12})),
            按钮([span({}),具名图标.加号16({'size':14})],
                尺寸='sm',附加类='zoomButton',
                无障碍名=标签['into'],禁用=缩放>=最大固定缩放,
                按下=自身.点击_放大按钮),
        ]

        #三枚按钮收齐后才知道这一轮有没有菜单节点
        菜单=自身.计算菜单(标签)
        if 菜单 is not None:
            子.append(菜单)

        #根上的角色和露出标记给读屏与样式用
        return div({
            'class':'panel visible' if 可见 else 'panel',
            'data-dsh-css':样式模块,
            'role':'toolbar',
            'aria-label':标签['controls'],
            'data-document-zoom-controls':'',
            'data-document-zoom-visible':'' if 可见 else None,
            '指针进入时':自身.进入,
            '指针离开时':自身.离开,
        },*子)

    def 通知活动(自身):
        '菜单、悬停或焦点有一个在，控件就算活动'
        回调=自身.属性.get('onActiveChange')
        if 回调 is not None:
            回调(自身.开 or 自身.悬停 or 自身.聚焦)

    def 进入(自身,事件:object):
        '指针进来'
        自身.悬停=True
        自身.通知活动()

    def 离开(自身,事件:object):
        '指针离开'
        自身.悬停=False
        自身.通知活动()

    def 点击_缩小按钮(自身,事件:object=None):
        '缩小一档'
        自身.属性['onZoom'](步进缩放(自身.显示值(),-1))

    def 点击_放大按钮(自身,事件:object=None):
        '放大一档'
        自身.属性['onZoom'](步进缩放(自身.显示值(),1))

    def 点击_菜单按钮(自身,事件:object=None):
        '打开或关上比例菜单'
        自身.开=not 自身.开
        自身.通知活动()
        自身.刷新()

    def 绑定选中(自身,标识:str)->可调用:
        '档位菜单每一行配一个只认自己标识的回调'
        def 选中(事件:object=None):
            自身.选了(标识)
        return 选中

    def 选了(自身,标识:str):
        '适应宽度，或设成这一档'
        自身.开=False
        自身.通知活动()
        if 标识=='fit-width':
            自身.属性['onFitWidth']()
        else:
            自身.属性['onZoom'](float(标识))


class 缩放菜单(div):
    '打开时的档位列'

    def __init__(自身,档位行:list):
        super().__init__({'class':'zoomMenu','data-dsh-css':样式模块,'role':'menu'},*档位行)
