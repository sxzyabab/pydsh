'分区台账投影成面板标题行，并记住读者拖排的顺序'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['分区条目']


@数据类(frozen=True)
class 分区条目:
    '一个分区标题行。标识是登记 id，标题是解析后的字，顺序用来排初次名册'
    标识:str
    标题:str
    顺序:int=0
