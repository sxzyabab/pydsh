'JSON 兼容值的紧凑编码、分离快照、无损判定与结构深比较'
from __future__ import annotations
lazy import json

__all__=['json值工具']

class json值工具:
    'JSON 兼容值的编码、快照、判定与深比较'

    @staticmethod
    def _编码json(待编码值:object)->str:
        '编成紧凑 JSON。非字符串键在此处拒绝，非有限数由 allow_nan=False 拒绝'
        #只查键。负零、稀疏数组、环不再自写解释器，环和非有限数交给 json
        待查=[待编码值]
        见过的容器身份=set()
        while len(待查)>0:
            当前=待查.pop()
            if isinstance(当前,dict):
                身份=id(当前)
                if 身份 in 见过的容器身份:
                    continue
                见过的容器身份.add(身份)
                for 对象键,子值 in 当前.items():
                    if not isinstance(对象键,str):
                        raise TypeError('JSON 对象键必须是字符串')
                    if isinstance(子值,(dict,list,tuple)):
                        待查.append(子值)
                continue
            if isinstance(当前,(list,tuple)):
                身份=id(当前)
                if 身份 in 见过的容器身份:
                    continue
                见过的容器身份.add(身份)
                for 子值 in 当前:
                    if isinstance(子值,(dict,list,tuple)):
                        待查.append(子值)
        return json.dumps(待编码值,ensure_ascii=False,separators=(',',':'),allow_nan=False)

    @staticmethod
    def 快照json值(待快照值:object)->object|None:
        '用标准库 JSON 往返分离一份值；无法无损编码时抛 ValueError。JSON null 原样返回 None'
        try:
            return json.loads(json值工具._编码json(待快照值))
        except (TypeError,ValueError) as 错误:
            raise ValueError('值不能无损编码成 JSON：'+str(错误)) from None

    @staticmethod
    def 是否json值(待判定值:object)->bool:
        '与快照json值同一套规则，但不分离值'
        try:
            json值工具._编码json(待判定值)
        except (TypeError,ValueError):
            return False
        return True

    @staticmethod
    def 深相等json(左侧值:object,右侧值:object)->bool:
        '结构比较 JSON 兼容值。数字不区分 int 与 float，布尔不和数字相等'
        if 左侧值 is 右侧值:
            return True
        if 左侧值 is None or 右侧值 is None:
            return False
        左侧是布尔=type(左侧值) is bool
        右侧是布尔=type(右侧值) is bool
        if 左侧是布尔 or 右侧是布尔:
            return 左侧是布尔 and 右侧是布尔 and 左侧值==右侧值
        if isinstance(左侧值,(int,float)) and isinstance(右侧值,(int,float)):
            return 左侧值==右侧值
        if type(左侧值) is not type(右侧值):
            return False
        if isinstance(左侧值,list):
            if len(左侧值)!=len(右侧值):
                return False
            return all(json值工具.深相等json(左侧值[索引],右侧值[索引]) for 索引 in range(len(左侧值)))
        if isinstance(左侧值,dict):
            if set(左侧值.keys())!=set(右侧值.keys()):
                return False
            return all(json值工具.深相等json(左侧值[对象键],右侧值[对象键]) for 对象键 in 左侧值)
        return 左侧值==右侧值
