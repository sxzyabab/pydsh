'语言服务器标准输入宿主的失败'
from __future__ import annotations

__all__=['语言服务器标准输入错误','帧协议错误']


class 语言服务器标准输入错误(Exception):
    '本包失败的基类'


class 帧协议错误(语言服务器标准输入错误,ValueError):
    '头超限、Content-Length 非法，或正文超过调用方上限'
