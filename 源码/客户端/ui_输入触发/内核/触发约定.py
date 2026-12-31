'触发检测和菜单归约的类型。实现在同目录的菜单归约，以及客户端里的控制器'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '触发命中','菜单状态','菜单事件','检测触发形','菜单归约形','精确匹配形',
    '引用编解码记录','触发源记录',
]

#字段 trigger / query / quoted / position / span
触发命中=dict#光标下的一个触发词

#字段 open / hit / generation / groups / highlight
菜单状态=dict#一个源一组；就绪且全空会自己关上

#type 为 hit / source-settled / source-failed / move / hover / close
菜单事件=dict#菜单归约事件

检测触发形=object#草稿、光标、守卫到命中或 None
菜单归约形=object#状态加事件到下一状态；空操作返回同一份
精确匹配形=object#在一个源的就绪组里按名字查找

@数据类(frozen=True,eq=False)
class 引用编解码记录:
    '登记边界归一后的引用编解码。包内只按中文属性调用'
    剪贴板文本:object
    序列化:object

@数据类(frozen=True,eq=False)
class 触发源记录:
    '登记边界归一后的触发源。包内只按中文属性读。身份相等，不作值比较'
    触发字符:str
    源名:str
    候选:object
    点选:object
    顺序:int|None=None
    显示组标题:bool|None=None
    页眉:object|None=None
    空格裁决:object|None=None
    回车裁决:object|None=None
    认领裁决:object|None=None
    预热:object|None=None
    词表:object|None=None
    订阅词表:object|None=None
    打开引用:object|None=None
    编解码:引用编解码记录|None=None
