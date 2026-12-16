'JSON 值辅助。快照是标准库 JSON 往返的分离副本；带值弱映射以弱键查找并强保留关联值，每个值只属于一个键'
import json,weakref
from ...基础设施.通用工具 import 最大安全整数
from .部分参数 import 部分参数,空
__all__=['快照json值','是否json值','是否安全整数','深相等json','带值弱映射','部分参数','空']

def _编码json(待编码值):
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

def 快照json值(待快照值):
    '用标准库 JSON 往返分离一份值；无法无损编码时抛 ValueError。JSON null 原样返回 None'
    try:
        return json.loads(_编码json(待快照值))
    except (TypeError,ValueError) as 错误:
        raise ValueError('值不能无损编码成 JSON：'+str(错误)) from None

def 是否json值(待判定值):
    '与快照json值同一套规则，但不分离值'
    try:
        _编码json(待判定值)
    except (TypeError,ValueError):
        return False
    return True

def 是否安全整数(待判定值):
    '''外来 JSON 里的整数是否在双精度可往返范围内。

    正负都接受；布尔不是整数；超出 2**53-1 的 int 与整值浮点都算越界
    '''
    if isinstance(待判定值,bool):
        return False
    if isinstance(待判定值,int):
        return abs(待判定值)<=最大安全整数
    if isinstance(待判定值,float):
        return 待判定值.is_integer() and abs(待判定值)<=最大安全整数
    return False

def 深相等json(左侧值,右侧值):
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
        return all(深相等json(左侧值[索引],右侧值[索引]) for 索引 in range(len(左侧值)))
    if isinstance(左侧值,dict):
        if set(左侧值.keys())!=set(右侧值.keys()):
            return False
        return all(深相等json(左侧值[对象键],右侧值[对象键]) for 对象键 in 左侧值)
    return 左侧值==右侧值

class 带值弱映射:
    """弱键查找，并强保留关联值的可迭代集合。
    每个值只能属于一个键；不做自动清理"""
    def __init__(自身):
        '构造空弱映射'
        自身._弱键到强保留值=weakref.WeakKeyDictionary()
        自身._强保留值列表=[]

    @property
    def values(自身):
        '按插入顺序的活强保留值'
        return tuple(自身._强保留值列表)

    def get(自身,查找键):
        '读键关联的值；缺席为 None'
        return 自身._弱键到强保留值.get(查找键)

    def 判断持有键(自身,查找键):
        '键是否有关联'
        return 查找键 in 自身._弱键到强保留值

    def set(自身,查找键,关联值):
        '把一个键与一个调用方唯一值关联'
        if 查找键 in 自身._弱键到强保留值:
            旧值=自身._弱键到强保留值[查找键]
            if 旧值 is 关联值:
                return 自身
            自身._摘掉(旧值)
        自身._弱键到强保留值[查找键]=关联值
        自身._强保留值列表.append(关联值)
        return 自身

    def delete(自身,查找键):
        '移除一个关联及其强保留值'
        if 查找键 not in 自身._弱键到强保留值:
            return False
        自身._摘掉(自身._弱键到强保留值.pop(查找键))
        return True

    def _摘掉(自身,关联值):
        '按对象身份移除。相等但不相同的值属于别的键，不能碰'
        for 下标 in range(len(自身._强保留值列表)):
            if 自身._强保留值列表[下标] is 关联值:
                del 自身._强保留值列表[下标]
                return

    def clear(自身):
        '移除每个关联与强保留值'
        自身._弱键到强保留值=weakref.WeakKeyDictionary()
        自身._强保留值列表.clear()
