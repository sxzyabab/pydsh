'耐久会话产物无法无损恢复或迁移时抛出的错误'
from __future__ import annotations

class 会话格式错误(Exception):
    '耐久会话产物无法无损恢复或迁移时抛出的错误'
    def __init__(自身,消息:str,原因:object=None):
        '记下消息与可选原因'
        super().__init__(消息)
        自身.name='SessionFormatError'
        if 原因 is not None:
            自身.__cause__=原因

class 会话格式不支持迁移错误(会话格式错误):
    '可读产物但其已发布源策略无受支持迁移'
    def __init__(自身,消息:str,原因:object=None):
        '记下消息与可选原因'
        super().__init__(消息,原因)
        自身.name='SessionFormatUnsupportedMigrationError'
