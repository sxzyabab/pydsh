'''SDK 客户端：以 JSON-RPC 驱动一个 harness 子进程。

线协议在兄弟包 sdk协议 里，本包只做客户端。
'''
from __future__ import annotations
lazy from . import (
    异常,
    类型,
    启动,
    拆除,
    客户端,
    高层,
)
lazy from .高层 import DeepSeekHarness
lazy from .异常 import SDK客户端错误,SDK启动错误,传输已关闭错误,请求超时错误,SDK协议错误,SDK拆除错误
lazy from .类型 import 运行结果

__all__=[
    'DeepSeekHarness','运行结果',
    'SDK客户端错误','SDK启动错误','传输已关闭错误','请求超时错误','SDK协议错误','SDK拆除错误',
]
