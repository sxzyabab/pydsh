'克劳德字面是 claude-code 里用竖线分隔的精确匹配。其它方言的匹配器是未锚定正则'
from __future__ import annotations
lazy import json,re
lazy from ...基础设施.通用工具 import 紧凑json编码

克劳德字面=re.compile(r'^[A-Za-z0-9_|]+\Z')#行尾用 \Z，对齐 JS 的 $

class 匹配器工具:
    '钩子匹配器的校验与命中'
    @staticmethod
    def 是否全匹配(匹配器:object)->bool:
        '缺席、空或 * 都算全匹配'
        return 匹配器 is None or 匹配器=='' or 匹配器=='*'

    @staticmethod
    def 编译正则(模式:str)->object:
        '编译未锚定匹配正则；非法模式返回 None。加 re.ASCII 对齐 JS 的 \\d\\w\\s'
        try:
            return re.compile(模式,re.ASCII)
        except re.error:
            #正则构造是 try 里唯一操作，因此只预期畸形模式语法失败
            return None

    @staticmethod
    def 诊断匹配器(匹配器:object,模式:str)->str|None:
        '桥接层接受配置组之前校验一条匹配器。有效则 None'
        if 匹配器工具.是否全匹配(匹配器):
            return None
        if 模式=='claude-code' and 克劳德字面.match(匹配器) is not None:
            return None
        if 匹配器工具.编译正则(匹配器) is None:
            return '非法 '+模式+' 正则匹配器 '+紧凑json编码(匹配器)
        return None

    @staticmethod
    def 判断匹配命中(匹配器:object,查询:str,模式:str)->bool:
        'Claude 字面模式对竖线备选项做精确匹配；其余是未锚定正则。非法正则返回假'
        if 匹配器工具.是否全匹配(匹配器):
            return True
        if 模式=='claude-code' and 克劳德字面.match(匹配器) is not None:
            return 查询 in 匹配器.split('|')
        正则=匹配器工具.编译正则(匹配器)
        if 正则 is None:
            return False
        return 正则.search(查询) is not None
