from __future__ import annotations
__all__=['标识构造']

def 标识构造(原始:object)->object:
    '原样返回。身份只在类型上区分，运行时就是这个值本身'
    return 原始
