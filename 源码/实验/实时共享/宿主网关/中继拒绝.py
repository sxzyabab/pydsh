'中继握手用这些状态永久结束一次注册。其它失败仍按普通节奏重连'
from __future__ import annotations
lazy import re
__all__=['中继拒绝','中继拒绝状态']

拒绝状态=(401,403,410,426)
拒绝句=re.compile(r'^relay refused registration status=(\d+)$')

def 中继拒绝(状态:object)->str|None:
    '握手状态是永久拒绝时给出说明，否则没有'
    if 状态 is not None and 状态 in 拒绝状态:
        return 'relay refused registration status='+str(状态)
    return None

def 中继拒绝状态(消息:object)->int|None:
    '从工人报上来的失败里读出决定它的状态。值得再试的失败没有状态'
    if not isinstance(消息,str):
        return None
    匹配=拒绝句.fullmatch(消息)
    if 匹配 is None:
        return None
    状态=int(匹配.group(1))
    if 状态 in 拒绝状态:
        return 状态
    return None
