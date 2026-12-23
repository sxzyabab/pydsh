'本包自用的描边字形，不改基础界面组件表'
from __future__ import annotations
from ..ui_基础界面组件 import 具名图标,描边图标工具,常规描边

__all__=['图标扁平列表','图标拖柄','图标关文件夹']


def 图标扁平列表(属性:dict|None=None)->object:
    '三条横线加点，会话面板开关'
    return 描边图标工具.描边图标(属性,'0 0 16 16',[
        'M6 3.5h7.5M6 8h7.5M6 12.5h7.5',
        'M2.6 3.5h.01M2.6 8h.01M2.6 12.5h.01',
    ],16,常规描边)


def 图标拖柄(属性:dict|None=None)->object:
    '三条横线，分区标题拖排'
    return 描边图标工具.描边图标(属性,'0 0 16 16',[
        'M4 5h8M4 8h8M4 11h8',
    ],14,常规描边)


def 图标关文件夹(属性:dict|None=None)->object:
    '工作目录行用闭合文件夹'
    return 具名图标.关文件夹16(属性)
