'资源模型的异常。协议登记冲突从这里抛'
from __future__ import annotations

__all__=['资源错误']


class 资源错误(Exception):
    '资源协议登记冲突。消息里写清是哪个协议'
