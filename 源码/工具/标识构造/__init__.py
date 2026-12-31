from __future__ import annotations
__all__=['标识构造工具']

class 标识构造工具:
    '名义类型原语：身份只在类型上区分，运行时原样返回传入值'

    @staticmethod
    def 标识构造(原始:object)->object:
        '原样返回。身份只在类型上区分，运行时就是这个值本身'
        return 原始
