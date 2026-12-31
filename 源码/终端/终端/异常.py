'''终端失败。

调用方不按旧的 DUPLICATE_*、NO_SESSION 这些词分支，消息里写明是哪一种。
清理失败要同时看见搭建和清理两段，所以单独一类。'''
from __future__ import annotations
lazy from ...依赖.工具 import 聚合错误

__all__=['终端错误','终端后端清理错误']

class 终端错误(Exception):
    'PTY 登记、查找或发送失败'

class 终端后端清理错误(聚合错误):
    '搭建失败之后，清理也失败了'
    def __init__(自身,搭建错误:object,清理错误:object):
        super().__init__([搭建错误,清理错误],'PTY 后端启动与清理都失败了')
        自身.搭建错误=搭建错误
        自身.清理错误=清理错误
