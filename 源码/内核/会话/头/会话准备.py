'一份尚未发表的精确会话，以及离开时只跑一次的释放回调'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ..日志.会话 import 会话
__all__=['会话准备']


class 会话准备:
    '一份尚未发表的精确会话，以及离开时只跑一次的释放回调'

    def __init__(自身,会话:会话,释放:可调用|None):
        '记下尚未发表的会话与它离开时要跑的回调'
        自身.会话=会话
        自身._释放=释放
        自身.已释放=False

    def 拆除(自身):
        '只释放一次。没有回调时什么也不做'
        if 自身.已释放:
            return
        自身.已释放=True
        if 自身._释放 is not None:
            自身._释放()

    @staticmethod
    def 创建(会话:会话,选项:dict|None=None)->会话准备:
        '把一份尚未发表的会话包进一次准备生命周期'
        return 会话准备(会话,(选项 or {}).get('release'))
