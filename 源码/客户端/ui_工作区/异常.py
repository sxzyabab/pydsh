'本包异常：目录浏览失败，以及跨包按名字认错误的两个读法'
from __future__ import annotations

__all__=['目录浏览错误']


class 目录浏览错误(Exception):
    '宿主目录业务失败。name 固定为 DirectoryBrowseError，插件包之间不共享异常类身份'
    名称='DirectoryBrowseError'

    def __init__(自身,消息:str,远程错误:object=None):
        '远程错误是宿主回执里的失败对象，可能缺席'
        自身.rpcError=远程错误
        自身.name=自身.名称
        super().__init__(消息)
