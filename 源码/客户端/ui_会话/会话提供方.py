'会话区域渲染：会话作用域座位的渲染语义，决定画子树还是画空分支'
from __future__ import annotations
__all__=['会话提供方工具']


class 会话提供方工具:
    '会话作用域座位的渲染语义'

    @staticmethod
    def 渲染会话区域(会话标识:str|None,属性:dict)->object|None:
        '没有会话标识时调用空分支，有时返回调用方给的子树'
        if 会话标识 is None:
            空=属性['empty'] if 'empty' in 属性 else None
            if 空 is None:
                return None
            结果=空()
            if 结果 is None:
                return None
            return 结果
        return 属性['children']
