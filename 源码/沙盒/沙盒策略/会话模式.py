'按会话的沙箱模式覆盖：会话日志即存储'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...内核.会话 import 会话,会话事件

沙盒模式表=('read-only','workspace-write','danger-full-access')

class 沙盒模式工具:
    '按会话的沙箱模式覆盖：会话日志即存储'

    @staticmethod
    def 折叠沙盒模式(状态:str|None,事件:会话事件)->str|None:
        '最后一条 sandbox/mode 覆盖之前的折叠结果。事件对象只在这里读'
        if 事件.类型!='sandbox/mode':
            return 状态
        return 事件.数据['mode']

    @staticmethod
    def 设沙盒模式(会话:会话,模式:str):
        '会话沙箱模式覆盖的唯一写入：追加一条 sandbox/mode'
        会话.追加('sandbox/mode',{'mode':模式})

    @staticmethod
    def 生效沙盒模式(事件列表:list|None)->str|None:
        '会话的沙箱模式覆盖。日志里没有 sandbox/mode 则为 None，调用方再应用部署默认'
        if 事件列表 is None:
            return None
        状态=None
        for 事件 in 事件列表:
            状态=沙盒模式工具.折叠沙盒模式(状态,事件)
        return 状态
