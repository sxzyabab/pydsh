'JSONL 会话持久化失败与格式辅助失败'
from __future__ import annotations
lazy from ..会话持久化 import 持久化错误#持久化错误基类

__all__=[#仅中文公开名
    '会话已有写主错误','会话文件错误',
]

class 会话已有写主错误(持久化错误):
    '另一持有者仍占锁时'
    def __init__(自身,标识:str):
        '记下被争用的会话身份'
        自身.id=标识
        super().__init__(f'会话 {标识!s} 已被另一个写者持有')

class 会话文件错误(持久化错误):
    '已存会话文件的字节不符合 JSONL 或 Zstandard 格式'
