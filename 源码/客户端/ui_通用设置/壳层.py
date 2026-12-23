'设置壳里的三段槽内容：触发器、面板标题和关闭名的隐藏文本'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import span
from ..ui_基础界面组件 import 具名图标
from ..ui_基础界面组件 import 组件
from .样式_壳层 import 样式模块,所有样式

__all__=[
    '触发内容','页眉内容','关闭标签','所有样式',
]


@数据类(frozen=True)
class 触发内容规格:
    '触发器内容这一轮要画的东西'
    是否宽栏:bool


def 读触发内容规格(属性:dict)->触发内容规格:
    '外部份额只在这里读一次。wide 只有 True 才算宽栏，其余都按窄栏画'
    return 触发内容规格(是否宽栏=属性['wide'] is True)


class 触发内容(组件):
    '触发器里的设置图标。宽栏才带「设置」'
    __样式表__=所有样式
    必需份额=('wide',)

    def 渲染(自身)->object:
        '宽栏 16 加文字，窄栏 18 只有图标。外壳不占布局'
        宽=读触发内容规格(自身.属性).是否宽栏
        尺寸=16 if 宽 else 18
        图=具名图标.设置16({'size':尺寸})
        if 宽 is False:
            return span({'style':'display:contents'},图)
        return span({'style':'display:contents'},
            图,span({'class':'triggerLabel','data-dsh-css':样式模块},'设置'))


class 页眉内容(组件):
    '面板标题，原文是设置'

    def 渲染(自身)->object:
        '标题文本。外壳不占布局'
        return span({'style':'display:contents'},span({},'设置'))


class 关闭标签(组件):
    '关闭按钮里视觉上隐藏的名字，原文是关闭'

    def 渲染(自身)->object:
        '关闭二字。外壳不占布局'
        return span({'style':'display:contents'},span({},'关闭'))
