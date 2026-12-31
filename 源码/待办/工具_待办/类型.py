'待办三态与一条待办。整表替换，条目没有稳定身份'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
__all__=['待办状态','待办条目']

待办状态=['pending','in_progress','completed']#未开始、正在做、已完成

@数据类
class 待办条目:
    '一条待办。内容是修剪后的短句，状态是三态之一'
    内容:str
    状态:str
