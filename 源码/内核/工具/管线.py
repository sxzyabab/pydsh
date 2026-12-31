'''站与管线把顺序写成值：站A >> 站B 得到管线。

管线只排顺序，异常原样抛出。
'''
from __future__ import annotations
lazy from ...基础设施.通用工具 import 重载运算符
__all__=('站','管线')

class 站:
    '管线的一站。接收一个状态，交回下一个状态或最终值'
    @重载运算符('r>>')
    @重载运算符('()')
    def 接收(自身,状态:object)->object:
        '处理一个状态并交回结果'
        raise NotImplementedError('站.接收')

    @重载运算符('>>')
    def 串联(自身,下一站:object)->管线:
        '先本站再下一站，得到一条管线'
        return 管线(自身,下一站)

class 管线(站):
    '按顺序执行的一组站。接收值逐站传递，交回最后一站的结果'
    def __init__(自身,*站列表:object):
        '记下站序列'
        自身.站列表=list(站列表)

    @重载运算符('>>')
    def 接入(自身,下一站:object)->管线:
        '在末尾追加一站，返回自身，便于链式书写'
        自身.站列表.append(下一站)
        return 自身

    @重载运算符('r>>')
    @重载运算符('()')
    def 接收(自身,状态:object)->object:
        '逐站传递状态，异常不拦'
        for 站项 in 自身.站列表:
            状态=状态 >> 站项
        return 状态

    def __repr__(自身)->str:
        return ' >> '.join(repr(站项) for 站项 in 自身.站列表)
