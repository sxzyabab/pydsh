'市场索引的 JSON 字段读取：路径化错误、局部文本与类型校验'
from __future__ import annotations
lazy import re#模块层编译一次
lazy from dataclasses import dataclass as 数据类

__all__=('市场索引错误',)

class 市场索引错误(Exception):
    '索引违反格式 1；path 是违规值的 JSON 路径，例如 $.plugins[0].versions[1].version'
    def __init__(自身,路径:str,原因:str):
        '记下违规值的 JSON 路径和被违反的规则。规则文本按机器比对原样保留'
        super().__init__(路径+' '+原因)
        自身.name='MarketIndexError'
        自身.path=路径
        自身.reason=原因

#显式 null 与键缺席走不同分支：缺席在调用处按默认值处理，null 一律按类型失败
语言标识=re.compile(r'^[a-z]{2,8}(?:-[a-z0-9]{1,8})*\Z',re.ASCII)

@数据类(frozen=True)
class 单语局部文本:
    '局部文本的一种形态：一个对所有语言都成立的字符串'
    文本:str

    def 转字典(自身)->str:
        '交回线上形态的字符串'
        return 自身.文本

@数据类(frozen=True)
class 多语局部文本:
    '局部文本的另一种形态：小写语言 id 到文本，必须有 en'
    语言表:tuple#((语言,文本),...)，保持索引里写下的先后

    def 转字典(自身)->dict:
        '交回线上形态的语言表'
        return dict(自身.语言表)

class 字段读取:
    '市场索引 JSON 的字段读取：类型校验与局部文本。成员缺席由调用方按 键 in 对象 判定'
    @staticmethod
    def 失败(路径:str,原因:str):
        '抛出第一条被违反的规则'
        raise 市场索引错误(路径,原因)

    @staticmethod
    def 获取对象(值:object,路径:str)->dict:
        '要求普通 dict。数组、null 和其他类型都不是对象'
        if type(值) is not dict:
            字段读取.失败(路径,'must be an object')
        return 值

    @staticmethod
    def 获取字符串(值:object,路径:str)->str:
        '要求含非空白字符的字符串，原文字不裁剪'
        if not isinstance(值,str) or 值.strip()=='':
            字段读取.失败(路径,'must be a string with a non-whitespace character')
        return 值

    @staticmethod
    def 读局部文本(值:object,路径:str)->单语局部文本|多语局部文本:
        '读局部文本。字符串收成单语，语言表必须用小写语言 id 且含 en'
        if isinstance(值,str):
            return 单语局部文本(字段读取.获取字符串(值,路径))
        对象=字段读取.获取对象(值,路径)
        语言表=[]
        for 语言,成员 in 对象.items():
            if 语言标识.fullmatch(语言) is None:
                字段读取.失败(路径+'.'+语言,'must be keyed by a lowercase language id')
            语言表.append((语言,字段读取.获取字符串(成员,路径+'.'+语言)))
        if 'en' not in 对象:
            字段读取.失败(路径,'must contain en')
        return 多语局部文本(tuple(语言表))
