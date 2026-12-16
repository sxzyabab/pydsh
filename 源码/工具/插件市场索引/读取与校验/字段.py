'市场索引的 JSON 字段读取：路径化错误、缺席哨兵与局部文本'
import re

__all__=('市场索引错误',)

class 市场索引错误(Exception):
    '索引违反格式 1；path 是违规值的 JSON 路径，例如 $.plugins[0].versions[1].version'
    def __init__(自身,路径,原因):
        '记下违规值的 JSON 路径和被违反的规则。规则文本按机器比对原样保留'
        super().__init__(路径+' '+原因)
        自身.name='MarketIndexError'
        自身.path=路径
        自身.reason=原因

#缺席必须和 JSON null 分开，后面的可选字段靠这个哨兵判断没写
未提供=object()
语言标识=re.compile(r'^[a-z]{2,8}(?:-[a-z0-9]{1,8})*\Z',re.ASCII)

def 失败(路径,原因):
    '抛出第一条被违反的规则'
    raise 市场索引错误(路径,原因)

def 获取对象(值,路径):
    '要求普通 dict。数组、null 和其他类型都不是对象'
    if type(值) is not dict:
        失败(路径,'must be an object')
    return 值

def 获取字符串(值,路径):
    '要求含非空白字符的字符串，原文字不裁剪'
    if not isinstance(值,str) or 值.strip()=='':
        失败(路径,'must be a string with a non-whitespace character')
    return 值

def 可选(对象,键,路径,读取):
    '键缺席时返回未提供，否则用读取函数解析'
    if 键 not in 对象:
        return 未提供
    return 读取(对象[键],路径+'.'+键)

def 读局部文本(值,路径):
    '读局部文本。对象的键必须是小写语言 id，且必须有 en'
    if isinstance(值,str):
        return 获取字符串(值,路径)
    对象=获取对象(值,路径)
    文本={}
    for 语言,成员 in 对象.items():
        if 语言标识.fullmatch(语言) is None:
            失败(路径+'.'+语言,'must be keyed by a lowercase language id')
        文本[语言]=获取字符串(成员,路径+'.'+语言)
    if 'en' not in 文本:
        失败(路径,'must contain en')
    return 文本
