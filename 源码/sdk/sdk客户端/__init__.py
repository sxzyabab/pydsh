'''SDK 客户端：以 JSON-RPC 驱动一个 harness 子进程。

线协议在兄弟包 sdk协议 里，本包只做客户端。
'''
from . import (
    异常,
    类型,
    启动,
    拆除,
    客户端,
    高层,
)
from .客户端 import Harness客户端,归一化输入,查询输入,通知订阅#底层客户端
from .高层 import DeepSeekHarness,Harness会话,运行活动,校验会话事件,抽出最终回复#高层运行 API

__all__=[
    '异常','类型','启动','拆除','客户端','高层',
    'Harness客户端','归一化输入','查询输入','通知订阅',
    'DeepSeekHarness','Harness会话','运行活动','校验会话事件','抽出最终回复',
]
