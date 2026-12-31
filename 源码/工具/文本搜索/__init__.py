'内存列表的多语言模糊搜索。短名走子串或词首子序列，长文本只走连续子串'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import unicodedata
lazy from dataclasses import dataclass as 数据类#冻结值对象
lazy from ...工具.值 import 解析数据类,字段

__all__=['本地化取值','文本搜索索引']

#档位底分。子序列命中再加 [0,1) 的对齐分。精确的 1 留给前缀档
模糊前缀=4
模糊子串=3
模糊子序列=2
子串档=1

#分解去不掉笔画的字母，按上游固定表收成基字母
笔画表={
    'ø':'o','Ø':'O','ł':'l','Ł':'L','đ':'d','Đ':'D',
    'ð':'d','Ð':'D','ı':'i','ħ':'h','Ħ':'H','ŧ':'t','Ŧ':'T',
}

def 本地化取值(文本:str|dict|None)->tuple:
    '纯字符串收成一项。字典收每种语言的值。没有文本时为空'
    if 文本 is None:
        return ()
    if isinstance(文本,str):
        return (文本,)
    return tuple(文本.values())

class 文本形态工具:
    '搜索用的文本形态：宽度与变音不敏感的去标记，以及词首判定'
    @staticmethod
    def 去标记(原文本:str)->str:
        '可打印 ASCII 原样返回。其余去掉宽度和拉丁变音，大小写留着认驼峰'
        if 原文本.isascii() and 原文本.isprintable():
            return 原文本
        拆开=unicodedata.normalize('NFKD',原文本)
        #0x0300 到 0x036F 是 Unicode 组合附加符号区，只剥拉丁变音
        去变音=''.join(字符 for 字符 in 拆开 if not 0x0300<=ord(字符)<=0x036F)
        合宽=unicodedata.normalize('NFKC',去变音)
        return ''.join(笔画表.get(字符,字符) for 字符 in 合宽)

    @staticmethod
    def 是否无空格文字(字符:str)->bool:
        '汉字、假名、谚文不靠空格分词，每个字都是词首'
        #码位区间依次是扩展 A 与基本汉字、兼容汉字、假名、谚文
        码位=ord(字符)
        if 0x3400<=码位<=0x4DBF or 0x4E00<=码位<=0x9FFF or 0xF900<=码位<=0xFAFF:
            return True
        if 0x3040<=码位<=0x30FF:
            return True
        if 0x1100<=码位<=0x11FF or 0xAC00<=码位<=0xD7AF:
            return True
        return False

    @staticmethod
    def 是否词首(文本:str,下标:int)->bool:
        '串首、分隔符之后、驼峰抬升、无空格文字的当前字'
        if 下标==0:
            return True
        字符=文本[下标]
        前字符=文本[下标-1]
        if not 前字符.isalnum():
            return True
        if 文本形态工具.是否无空格文字(字符):
            return True
        return 字符.isupper() and 前字符.islower()

@数据类(frozen=True)
class 查询词:
    '一个查询词的两种形态。分档时两种形态都不再各算一遍'
    去标记文本:str
    折叠文本:str

    @classmethod
    def 从查询段(类,查询段:str)->查询词:
        '去标记一次，折叠形态随之定下'
        去标记文本=文本形态工具.去标记(查询段)
        return 类(去标记文本,去标记文本.lower())

@数据类(frozen=True)
class 已准备名称:
    '一条模糊键的去标记形态、折叠形态与各词首位置。子序列分只认从词首对齐的匹配'
    去标记文本:str
    折叠文本:str
    词首位置:tuple

    @classmethod
    def 从原文(类,原文:str)->已准备名称:
        '词首位置在建索引时一次算出，之后每次子序列尝试直接取用'
        去标记文本=文本形态工具.去标记(原文)
        词首位置=[]
        for 下标 in range(len(去标记文本)):
            if 文本形态工具.是否词首(去标记文本,下标):
                词首位置.append(下标)
        return 类(去标记文本,去标记文本.lower(),tuple(词首位置))

    def 计算子序列分(自身,词项:查询词)->float|None:
        '只认从词首对齐的子序列。对不上就没有分'
        #先按序过滤，对不上的名称不必逐个词首试
        位置=0
        for 字符 in 词项.折叠文本:
            位置=自身.折叠文本.find(字符,位置)
            if 位置<0:
                return None
            位置+=1
        首字=词项.去标记文本[0].lower()
        最好=None
        for 起点 in 自身.词首位置:
            if 自身.去标记文本[起点].lower()!=首字:
                continue
            #尾段先切再折叠：折叠可能改变个别字母的长度，切点必须落在折叠之前。
            #上游在此缓存 fuzzysort 目标对象，本实现的切片本身就很便宜，不缓存
            尾折叠=自身.去标记文本[起点:].lower()
            下标=0
            末位=0
            对齐=True
            for 字符 in 词项.折叠文本:
                找到=尾折叠.find(字符,下标)
                #首字必须正落在词首，其余字只要按序出现
                if 找到<0 or (下标==0 and 找到!=0):
                    对齐=False
                    break
                末位=找到
                下标=找到+1
            if not 对齐:
                continue
            跨度=末位+1
            紧密=len(词项.折叠文本)/跨度
            靠前=1/(1+起点)
            #连续度为主、词首越靠前越高。封顶 0.99，避免和前缀档的 1 相撞
            得分=min(0.99,紧密*0.85+靠前*0.15)
            最好=得分 if 最好 is None else max(最好,得分)
        return 最好

@数据类(frozen=True)
class 已准备键:
    '一条目搜索文本准备后的形态：模糊名称与已折叠的子串，匹配时直接比较'
    模糊:tuple
    子串:tuple

    def 计算总分(自身,词列表:list)->float|int|None:
        '每个词都要命中。总分是各词最高档之和，任一词不命中就没有分'
        总分=0
        for 词项 in 词列表:
            最好=None
            #模糊键：连续命中按位置定档，否则从词首对齐试子序列
            for 名称 in 自身.模糊:
                位置=名称.折叠文本.find(词项.折叠文本)
                if 位置==0:
                    候选=模糊前缀
                elif 位置>0:
                    候选=模糊子串
                else:
                    子序列分=名称.计算子序列分(词项)
                    if 子序列分 is None:
                        continue
                    候选=模糊子序列+子序列分
                最好=候选 if 最好 is None else max(最好,候选)
            #子串键只认连续命中
            for 子串文本 in 自身.子串:
                if 词项.折叠文本 in 子串文本:
                    最好=子串档 if 最好 is None else max(最好,子串档)
            if 最好 is None:
                return None
            总分+=最好
        return 总分

@解析数据类(错误=ValueError)
class 条目搜索键:
    '一条目交给索引的搜索文本。模糊键与子串键分开，空串与缺值已在入口丢掉'
    模糊:tuple[str,...]=字段(键名='fuzzy')
    子串:tuple[str,...]=字段(键名='substring')

    @classmethod
    def 从字典(类,键字典:dict)->条目搜索键:
        '调用方的搜索文本。缺席与空值都当没有这一类键，空串与非字符串在入口丢掉，多余键不读'
        模糊来源=键字典['fuzzy'] if 'fuzzy' in 键字典 else None
        子串来源=键字典['substring'] if 'substring' in 键字典 else None
        模糊=[]
        if 模糊来源 is not None:
            for 候选值 in 模糊来源:
                if isinstance(候选值,str) and 候选值!='':
                    模糊.append(候选值)
        子串=[]
        if 子串来源 is not None:
            for 候选值 in 子串来源:
                if isinstance(候选值,str) and 候选值!='':
                    子串.append(候选值)
        return 类.解析({'fuzzy':模糊,'substring':子串})

class 原文形态表:
    '一份索引收过的原文字符串及其可匹配形态。更新时按原文沿用上一份索引'
    def __init__(自身,沿用:原文形态表|None=None):
        '沿用来自被更新的索引。新索引只记自己条目用到的原文'
        自身.沿用=沿用
        自身.模糊={}
        自身.子串={}

    def 准备名称(自身,原文:str)->已准备名称:
        '同一原文字符串只去标记一次。沿用命中就不重算'
        名称=自身.模糊.get(原文)
        if 名称 is None and 自身.沿用 is not None:
            名称=自身.沿用.模糊.get(原文)
        if 名称 is None:
            名称=已准备名称.从原文(原文)
        自身.模糊[原文]=名称
        return 名称

    def 准备折叠(自身,原文:str)->str:
        '同一原文字符串只折叠一次。沿用命中就不重算'
        折叠=自身.子串.get(原文)
        if 折叠 is None and 自身.沿用 is not None:
            折叠=自身.沿用.子串.get(原文)
        if 折叠 is None:
            折叠=文本形态工具.去标记(原文).lower()
        自身.子串[原文]=折叠
        return 折叠

    def 准备键(自身,条目键:条目搜索键)->已准备键:
        '把一条条目搜索键的两类原文都准备成可匹配形态'
        模糊=tuple(自身.准备名称(原文) for 原文 in 条目键.模糊)
        子串=tuple(自身.准备折叠(原文) for 原文 in 条目键.子串)
        return 已准备键(模糊,子串)

class 文本搜索索引:
    '按引用持有条目列表。列表或键变了要换一份新索引'
    def __init__(自身,条目:list,取键:可调用,沿用:原文形态表|None=None):
        '建的时候每条调用一次取键，把它的搜索文本准备成可匹配形态'
        形态表=原文形态表(沿用)
        键表=[]
        for 条目项 in 条目:
            键表.append(形态表.准备键(条目搜索键.从字典(取键(条目项))))
        自身.条目=条目
        自身.条目键表=tuple(键表)
        自身.形态表=形态表

    def 更新(自身,条目:list,取键:可调用)->文本搜索索引:
        '完整新列表做成新索引。本索引准备过的原文字符串会复用'
        return 文本搜索索引(条目,取键,自身.形态表)

    def 搜索(自身,查询:str)->list:
        '空白查询返回建索引时的列表本身。否则总分高的在前，同分保持原顺序'
        词列表=[]
        for 查询段 in 查询.strip().split():
            词项=查询词.从查询段(查询段)
            #只有组合符号的查询词折叠后为空，不约束任何条目
            if 词项.折叠文本=='':
                continue
            词列表.append(词项)
        if len(词列表)==0:
            return 自身.条目
        排名=[]
        for 序号,键 in enumerate(自身.条目键表):
            总分=键.计算总分(词列表)
            if 总分 is not None:
                排名.append((-总分,序号))
        排名.sort()
        return [自身.条目[排名项[1]] for 排名项 in 排名]
