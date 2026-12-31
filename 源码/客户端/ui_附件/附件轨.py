'草稿附件轨：横向滚动盒与两端的空标记'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from .样式_附件轨 import 样式模块,所有样式

__all__=['附件轨','轨道标签','所有样式']


@数据类(frozen=True)
class 轨道标签:
    '轨道上的固定文案。调用方没给哪一条就是空串'
    组名:str
    向左:str
    向右:str


class 附件轨(div):
    '水平排列草稿附件。滚动条藏起，翻页箭头已删（原按几何显隐，需句柄）'

    def __init__(自身,项列:list,标签:轨道标签):
        '整条轨一次建成，滚动交给样式'
        盒子=[]
        for 项 in 项列:
            盒子.append(div({'class':'item','data-dsh-css':样式模块},项))
        super().__init__({
            'class':'root',
            'data-dsh-css':样式模块,
        },div({
            'class':'rail',
            'data-dsh-css':样式模块,
            'role':'group',
            'aria-label':标签.组名,
        },*盒子))
