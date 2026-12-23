'本包异常：目录浏览失败，以及跨包按名字认错误的两个读法'
from __future__ import annotations

__all__=['目录浏览错误','错误名','远程码']


class 目录浏览错误(Exception):
    '宿主目录业务失败。name 固定为 DirectoryBrowseError，插件包之间不共享异常类身份'
    名称='DirectoryBrowseError'

    def __init__(自身,消息:str,远程错误:object=None):
        '远程错误是宿主回执里的失败对象，可能缺席'
        自身.rpcError=远程错误
        自身.name=自身.名称
        super().__init__(消息)


def 错误名(错误:object)->str:
    '插件包按 name 认异常，没有 name 时用类型名'
    if not issubclass(type(错误),BaseException):
        return ''
    名=错误.__dict__.get('name')
    return 名 if type(名) is str and 名!='' else type(错误).__name__


def 远程码(错误:object)->object:
    '读 rpcError.code。字典和对象两种都认'
    远程=错误.__dict__.get('rpcError')
    if type(远程) is dict:
        return 远程.get('code')
    if 远程 is None:
        return None
    return getattr(远程,'code',None)
