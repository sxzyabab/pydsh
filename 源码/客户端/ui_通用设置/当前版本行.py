'当前版本行。版本号来自部署给出的客户端版本'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import div,span
from ..ui_基础界面组件 import 组件
from ..ui_入口 import 客户端版本
from .样式_当前版本行 import 样式模块,所有样式

__all__=['当前版本行','所有样式']


@数据类(frozen=True)
class 当前版本行规格:
    '当前版本行这一轮要显示的东西'
    版本:str|None


def 读当前版本行规格()->当前版本行规格:
    '部署没给版本时不显示'
    return 当前版本行规格(版本=客户端版本())


class 当前版本行(组件):
    '当前版本。没有版本号就不显示'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '版本缺席时留空，有值则写成一行'
        版本=读当前版本行规格().版本
        if 版本 is None:
            return span({'style':'display:contents'})
        return div({'class':'row','data-dsh-css':样式模块},f'当前版本：{版本}')
