'市场索引的版本规则：SemVer 区间、发布时间戳与版本表'
from __future__ import annotations
lazy import math
lazy import re#模块层编译一次
lazy from dataclasses import dataclass as 数据类
lazy from .读取与校验.字段 import 字段读取
lazy from .读取与校验.类型 import 市场引擎,市场版本
lazy from .网址 import 网址规则

__all__=()

#式子按 SemVer 2.0.0 与 node 的范围写法：数字段无前导零，比较符、波浪、插入和连字符范围分开认
数字='(?:0|[1-9]\\d*)'
预发布段=f'(?:{数字}|\\d*[a-zA-Z-][0-9a-zA-Z-]*)'
语义版本=re.compile(
    f'^{数字}\\.{数字}\\.{数字}(?:-{预发布段}(?:\\.{预发布段})*)?(?:\\+[0-9a-zA-Z-]+(?:\\.[0-9a-zA-Z-]+)*)?\\Z',
    re.ASCII,
)
最大发布时间戳=10**11#发布秒须小于 10^11
比较运算符=re.compile(r'^(?:<=|>=|<|>|=)\s*',re.ASCII)
部分版本=re.compile(
    r'v?(?:(?:0|[1-9]\d*)|[xX*])(?:\.(?:(?:0|[1-9]\d*)|[xX*])){0,2}'
    r'(?:-(?:(?:0|[1-9]\d*)|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:(?:0|[1-9]\d*)|\d*[a-zA-Z-][0-9a-zA-Z-]*))*)?'
    r'(?:\+[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*)?',
    re.ASCII,
)
连字符范围=re.compile(r'\s+-\s+',re.ASCII)

@数据类(frozen=True)
class 语义版本序:
    '一个精确 SemVer 版本的优先级。构建元数据不参与，发行版高于同号预发布'
    主:int
    次:int
    补:int
    预发布段:tuple|None#((种类,值),...)：种类 0 是数字段、1 是非数字段；None 表示发行版

    @classmethod
    def 从文本(类,版本:str)->语义版本序:
        '把精确 SemVer 拆成主次补与预发布段'
        无构建=版本.split('+',1)[0]
        if '-' in 无构建:
            核心,预发布=无构建.split('-',1)
            预发布段表=tuple(类.预发布键(段) for 段 in 预发布.split('.'))
        else:
            核心=无构建
            预发布段表=None
        号=核心.split('.')
        return 类(int(号[0]),int(号[1]),int(号[2]),预发布段表)

    @staticmethod
    def 预发布键(段:str)->tuple:
        '数字段低于非数字段'
        if 段.isdigit():
            return (0,int(段))
        return (1,段)

    @property
    def 排序键(自身)->tuple:
        '供降序排列使用的优先级'
        return (自身.主,自身.次,自身.补,0 if 自身.预发布段 is not None else 1,自身.预发布段 or ())

class 版本规则:
    '市场索引的版本规则：SemVer 区间、发布时间戳与版本表'

    @staticmethod
    def 是精确版本(文本:str)->bool:
        '文本是否是一个精确的 SemVer 版本'
        return 语义版本.fullmatch(文本) is not None

    @staticmethod
    def 是范围(文本:str)->bool:
        '文本是否是 SemVer 范围。空串表示任意版本；坏的比较器拒绝'
        文本=文本.strip()
        if 文本=='':
            return True
        for 或组 in 文本.split('||'):
            if not 版本规则.解析与组(或组):
                return False
        return True

    @staticmethod
    def 解析与组(文本:str)->bool:
        '解析一组用空白隔开的比较器，含波浪、插入和连字符范围'
        剩余=文本.strip()
        if 剩余=='':
            return False
        while 剩余!='':
            #以比较符开头时，运算符和版本必须成对，否则整组拒绝
            if 剩余[0] in '<>=':
                匹配=比较运算符.match(剩余)
                if 匹配 is None:
                    return False
                剩余=剩余[匹配.end():]
                版本=部分版本.match(剩余)
                if 版本 is None:
                    return False
                剩余=剩余[版本.end():].strip()
                continue

            #~> 与 ~^ 只剥标记，版本留到这一轮末尾认
            if 剩余.startswith('~>'):
                剩余=剩余[2:].lstrip()
            elif 剩余[0] in '~^':
                剩余=剩余[1:].lstrip()
            else:
                #连字符范围要左右都是版本；版本后紧贴非空白则拒绝
                版本=部分版本.match(剩余)
                if 版本 is None:
                    return False
                之后=剩余[版本.end():]
                连=连字符范围.match(之后)
                if 连 is not None:
                    右=部分版本.match(之后[连.end():])
                    if 右 is None:
                        return False
                    剩余=之后[连.end()+右.end():].strip()
                    continue
                if 之后!='' and not 之后[0].isspace():
                    return False
                剩余=之后.strip()
                continue
            版本=部分版本.match(剩余)
            if 版本 is None:
                return False
            剩余=剩余[版本.end():].strip()
        return True

    @staticmethod
    def 读范围(成员:object,位于:str)->str:
        '读 SemVer 范围，拒绝 workspace:'
        范围=字段读取.获取字符串(成员,位于)
        if 范围.startswith('workspace:'):
            字段读取.失败(位于,'must not be a workspace: range')
        if not 版本规则.是范围(范围):
            字段读取.失败(位于,'must be a SemVer range')
        return 范围

    @staticmethod
    def 读引擎(值:object,路径:str)->市场引擎:
        '读运行时要求。只保留 dsh，且不能是 workspace: 范围'
        对象=字段读取.获取对象(值,路径)
        if 'dsh' not in 对象:
            return 市场引擎(None)
        return 市场引擎(版本规则.读范围(对象['dsh'],路径+'.dsh'))

    @staticmethod
    def 读发布时间戳(值:object)->int|None:
        '读 Unix 秒。非布尔的整数，整值浮点收成 int；不在 [0, 10^11) 内返回 None'
        if isinstance(值,bool):
            return None
        if isinstance(值,int):
            秒=值
        elif isinstance(值,float) and math.isfinite(值) and 值.is_integer():
            秒=int(值)
        else:
            return None
        if 秒<0 or 秒>=最大发布时间戳:
            return None
        return 秒

    @staticmethod
    def 读市场版本(值:object,路径:str)->市场版本:
        '读一个精确版本：SemVer、Unix 秒、来源和引擎'
        对象=字段读取.获取对象(值,路径)
        版本=字段读取.获取字符串(对象['version'] if 'version' in 对象 else None,路径+'.version')
        if not 版本规则.是精确版本(版本):
            字段读取.失败(路径+'.version','must be an exact SemVer version')
        发布时间=版本规则.读发布时间戳(对象['publishTimestamp'] if 'publishTimestamp' in 对象 else None)
        if 发布时间 is None:
            字段读取.失败(路径+'.publishTimestamp','must be an integer number of Unix seconds in [0, 10^11)')
        来源=网址规则.读来源(对象['source'] if 'source' in 对象 else None,路径+'.source')
        引擎=市场引擎(None) if 'engines' not in 对象 else 版本规则.读引擎(对象['engines'],路径+'.engines')
        return 市场版本(版本,发布时间,来源,引擎)

    @staticmethod
    def 版本表(值:object,路径:str)->tuple:
        '读非空版本数组，拒绝重复，并按 SemVer 优先级降序排列'
        if type(值) is not list or len(值)==0:
            字段读取.失败(路径,'must be a non-empty array')
        见到=set()
        已解析=[]
        for 序号,成员 in enumerate(值):
            位于=路径+'['+str(序号)+']'
            条目=版本规则.读市场版本(成员,位于)
            if 条目.版本号 in 见到:
                字段读取.失败(位于+'.version','duplicates '+条目.版本号)
            见到.add(条目.版本号)
            已解析.append(条目)
        已解析.sort(key=版本规则.排序键,reverse=True)
        return tuple(已解析)

    @staticmethod
    def 排序键(条目:市场版本)->tuple:
        '一条已校验版本记录的 SemVer 优先级'
        return 语义版本序.从文本(条目.版本号).排序键
