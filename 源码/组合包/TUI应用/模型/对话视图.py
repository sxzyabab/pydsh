'''对话视图。一个会话在界面上的全部模型状态，纯内存，不碰终端'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .转录 import 转录
from .高度表 import 高度表
from .视口 import 视口
from .输入框 import 输入框
from .状态推导 import 状态推导
if 仅类型检查:
    from .块 import 显示密度

__all__=['对话视图']

class 对话视图:
    '一个会话的转录、视口、撰写器、状态与高度表'
    def __init__(自身,智能体:object,标题:str,密度:显示密度):
        '建全套模型状态'
        自身.智能体=智能体
        自身.标题=标题
        自身.转录=转录()
        自身.视口=视口()
        自身.输入框=输入框()
        自身.状态=状态推导()
        自身.表=高度表(80,密度)
        自身.上次总高=0
