'mcp 服务器管理器操作失败的异常'
from __future__ import annotations
__all__=['mcp管理器错误']


class mcp管理器错误(Exception):
    '条目非法、服务器未知、管理器已停止或清理不完整时抛出'
