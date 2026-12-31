'按凭证格式编出来的查找表。第一次用的时候才编译'
from __future__ import annotations

已编译=None
元字符='.*+?^${}()|[]\\'


class 格式表工具:
    '格式表编译时的字面转义'

    @staticmethod
    def 转义字面(字面:str)->str:
        '正则元字符前面加反斜杠，字面量才能放进交替'
        转义结果=[]
        for 字符 in 字面:
            if 字符 in 元字符:
                转义结果.append('\\')
            转义结果.append(字符)
        return ''.join(转义结果)


__all__=['格式表工具','已编译','元字符']
