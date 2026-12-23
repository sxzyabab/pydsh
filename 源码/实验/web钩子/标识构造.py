'webhook 不透明身份的标识构造'
from __future__ import annotations
from ...工具.标识构造 import 标识构造

def 网络钩子规则标识(原始标识:object)->object:
    '为 webhook 规则 id 做标识构造'
    return 标识构造(原始标识)

def 网络钩子来源标识(原始标识:object)->object:
    '为 webhook 适配器实例 id 做标识构造'
    return 标识构造(原始标识)

def 网络钩子投递标识(原始标识:object)->object:
    '为提供方投递 id 做标识构造'
    return 标识构造(原始标识)

__all__=['网络钩子规则标识','网络钩子来源标识','网络钩子投递标识']
