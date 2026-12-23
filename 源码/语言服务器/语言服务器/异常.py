'''语言服务器失败。按调用方的处置分类。

码不在这里。工具结果里的 LspError 码由语言服务器工具从这些类型映射。
这些类里，提供方非法、协议错误、响应畸形、需要工作区、工作区与源是改输入或改配置；
冲突是换一个没占过的标识；不可用是这个文件没有提供方；已拆除和内部错误不要重试同一实例；
不支持是换一种操作'''
from __future__ import annotations

class 语言服务器错误(Exception):
    '语言服务器失败的基类'
    def __init__(自身,消息:str,原因:object=None):
        '原因是对面缝抛来的原始失败，有就挂上'
        super().__init__(消息)
        if isinstance(原因,BaseException):
            自身.__cause__=原因

class 语言服务器提供方非法(语言服务器错误,ValueError):
    '提供方标识、扩展名或时限不合法，改登记才能过'

class 语言服务器冲突(语言服务器错误):
    '这个标识或扩展名已经有提供方'

class 语言服务器不可用(语言服务器错误,LookupError):
    '没有提供方处理这个文件'

class 语言服务器已拆除(语言服务器错误,RuntimeError):
    '实例或提供方已经拆除，不要再对它发请求'

class 语言服务器内部错误(语言服务器错误,RuntimeError):
    '宿主或子进程状态坏了，这次读到的结果不可信'

class 语言服务器不支持(语言服务器错误,NotImplementedError):
    '服务器没有这次请求要用的能力'

class 语言服务器协议错误(语言服务器错误,ValueError):
    '帧或协商结果对不上本宿主的协议'

class 语言服务器响应畸形(语言服务器错误,ValueError):
    '服务器结果的载荷对不上约定'

class 语言服务器需要工作区(语言服务器错误,ValueError):
    '这次调用没有会话工作区'

class 语言服务器工作区错误(语言服务器错误,ValueError):
    '工作区根解析不了，或不是目录'

class 语言服务器源错误(语言服务器错误,ValueError):
    '查询的源读不了、越出工作区，或超过字节上限'


#一个类型一个已经落过盘的码。子类不互相继承，顺序无关
失败码表=(
    (语言服务器提供方非法,'LSP_INVALID_PROVIDER'),
    (语言服务器冲突,'LSP_CONFLICT'),
    (语言服务器不可用,'LSP_UNAVAILABLE'),
    (语言服务器已拆除,'LSP_DISPOSED'),
    (语言服务器内部错误,'LSP_INTERNAL'),
    (语言服务器不支持,'LSP_UNSUPPORTED_OPERATION'),
    (语言服务器协议错误,'LSP_PROTOCOL'),
    (语言服务器响应畸形,'LSP_MALFORMED_RESPONSE'),
    (语言服务器需要工作区,'LSP_WORKSPACE_REQUIRED'),
    (语言服务器工作区错误,'LSP_WORKSPACE'),
    (语言服务器源错误,'LSP_SOURCE'),
)


def 取失败码(错误:object)->str:
    '''把语言服务器失败映射成工具结果里的稳定码。

    未登记的类型当场 KeyError，新增失败种类必须同时决定它的线上身份'''
    for 类型,码 in 失败码表:
        if isinstance(错误,类型):
            return 码
    raise KeyError(f'没有登记边界码的语言服务器失败类型：{type(错误).__name__}')
