'webhook 不透明身份的标识构造'
from __future__ import annotations
lazy from ...工具.标识构造 import 标识构造工具

def 网络钩子规则标识(原始标识:object)->object:
    '为 webhook 规则 id 做标识构造'
    return 标识构造工具.标识构造(原始标识)

__all__=['网络钩子规则标识']
