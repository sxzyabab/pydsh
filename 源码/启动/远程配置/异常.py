'''远程配置失败。

取值不对都是 ValueError。取回结果只区分两种报文拒绝，其余失败是基类本身：
`远程配置版本不符` 记成 version，`远程配置字段非法` 记成 fields。
端点、缓存记录和间隔表不进这两种，消息里已经写完整。'''
from __future__ import annotations
__all__=['远程配置错误','远程配置版本不符','远程配置字段非法']

class 远程配置错误(ValueError):
    '取回、校验或落盘远程配置失败'

class 远程配置版本不符(远程配置错误):
    '报文 schema_version 不是 1。取回结果的原因是 version'

class 远程配置字段非法(远程配置错误):
    '报文其余字段不合规。取回结果的原因是 fields'
