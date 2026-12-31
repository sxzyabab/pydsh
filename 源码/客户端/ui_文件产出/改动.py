'校验跨宿主路由的工作区改动记录，并寻址其摘要、对比与原生打开'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import quote,unquote,urlencode
lazy from ...基础设施.通用工具 import 是否整值数

__all__=[
    '已改文件路径','改动对比路径','改动打开路径',
    '已改文件路由','改动对比路由','改动打开路由','改动审阅地址前缀',
    '已改文件条目','改动摘要规格','对比行','对比块','改动对比规格',
    '审阅坐标',
    '读已改文件','读改动摘要','读改动对比',
    '是否已改文件','是否改动摘要','是否改动对比','是否改动事件',
    '改动摘要网址','改动对比网址','已改文件网址',
    '改动审阅地址','解析改动审阅地址',
]

已改文件路径='/api/changes.summary'
改动对比路径='/api/changes.diff'
改动打开路径='/api/changes.open'
已改文件路由=已改文件路径[1:]
改动对比路由=改动对比路径[1:]
改动打开路由=改动打开路径[1:]
改动审阅地址前缀='dsh-resource://changes-review/session/'
序号形态=re.compile(r'^\d+$')
回合形态=re.compile(r'^[1-9]\d*$')
行首形态=re.compile(r'^[+ -]')
十六进制字符=frozenset('0123456789abcdefABCDEF')


@数据类(frozen=True)
class 已改文件条目:
    '''改动摘要里的一行。
    二进制与过大只有真才算，二者都为真时按二进制显示。'''
    路径:str
    展示名:str
    增加:int
    删除:int
    二进制:bool=False
    过大:bool=False


@数据类(frozen=True)
class 改动摘要规格:
    '''一轮 workspace/changes 宣告的摘要。
    文件表是这一轮的完整表，界面可能只画前几行。'''
    回合:int
    文件表:tuple
    合计:int
    增加:int
    删除:int


@数据类(frozen=True)
class 对比行:
    '一行统一差异，记号是加号、减号或空格'
    记号:str
    文本:str


@数据类(frozen=True)
class 对比块:
    '一块统一差异，行号由块头与记号推出，行表只留记号与文本'
    旧起:int
    旧行数:int
    新起:int
    新行数:int
    行表:tuple


@数据类(frozen=True)
class 改动对比规格:
    '''一份文件的对比。
    kind 为 binary 或 oversized 时没有块表，
    为 text 时块表可能为空，
    coarse 表示逐行对比超时，按整个文件替换显示。'''
    路径:str
    展示名:str
    种类:str
    前有:bool
    后有:bool
    逐行超时:bool
    块表:tuple


@数据类(frozen=True)
class 审阅坐标:
    '''一轮审阅的地址坐标。
    会话标识是地址里解码后的原文，    序号与回合号都从 1 起。'''
    会话标识:str
    序号:int
    回合号:int


def 是否记录(值:object)->bool:
    '普通对象，排除数组和空'
    return type(值) is dict


def 是否已改文件(值:object)->bool:
    '''路径、展示名与行数齐全。
    binary 与 oversized 出现时必须是真，否则这一行不合法。'''
    if 是否记录(值) is not True:
        return False
    if 'path' not in 值 or 'display' not in 值:
        return False
    if type(值['path']) is not str or len(值['path'])==0:
        return False
    if type(值['display']) is not str or len(值['display'])==0:
        return False
    if 'added' not in 值 or 'deleted' not in 值:
        return False
    if 是否整值数(值['added']) is not True:
        return False
    if 是否整值数(值['deleted']) is not True:
        return False
    if 值.get('binary') is not True and 'binary' in 值:
        return False
    if 值.get('oversized') is not True and 'oversized' in 值:
        return False
    return True


def 是否改动摘要(值:object)->bool:
    '回合、完整文件表和行数合计'
    if 是否记录(值) is not True:
        return False
    if 'turn' not in 值 or 'total' not in 值:
        return False
    if 'files' not in 值 or type(值['files']) is not list:
        return False
    if 是否整值数(值['turn']) is not True or 值['turn']<=0:
        return False
    if 是否整值数(值['total']) is not True or 值['total']<0:
        return False
    if 'added' not in 值 or 是否整值数(值['added']) is not True or 值['added']<0:
        return False
    if 'deleted' not in 值 or 是否整值数(值['deleted']) is not True or 值['deleted']<0:
        return False
    for 文件 in 值['files']:
        if 是否已改文件(文件) is not True:
            return False
    return True


def 是否改动对比(值:object)->bool:
    '文本对比、二进制或过大'
    if 是否记录(值) is not True:
        return False
    if 'path' not in 值 or 'display' not in 值:
        return False
    if type(值['path']) is not str or len(值['path'])==0:
        return False
    if type(值['display']) is not str or len(值['display'])==0:
        return False
    if 'kind' not in 值:
        return False
    种类=值['kind']
    if 种类=='binary' or 种类=='oversized':
        return True
    if 种类!='text':
        return False
    if 'hunks' not in 值 or type(值['hunks']) is not list:
        return False
    for 名 in ('before','after','coarse'):
        if 名 not in 值 or type(值[名]) is not bool:
            return False
    for 块 in 值['hunks']:
        if 是否记录(块) is not True:
            return False
        for 字段 in ('oldStart','oldLines','newStart','newLines'):
            if 字段 not in 块:
                return False
            if 是否整值数(块[字段]) is not True or 块[字段]<0:
                return False
        if 'lines' not in 块 or type(块['lines']) is not list:
            return False
        for 行 in 块['lines']:
            if type(行) is not str:
                return False
            if 行首形态.match(行) is None:
                return False
    return True


def 是否改动事件(值:object)->bool:
    'workspace/changes 事件至少带回合号'
    if 是否记录(值) is not True:
        return False
    if 'turn' not in 值:
        return False
    return 是否整值数(值['turn']) is True and 值['turn']>0


def 读已改文件(值:object)->已改文件条目|None:
    '''校验并归一摘要里的一行，不合法时返回 None。
    binary 与 oversized 缺席时都是假。'''
    if 是否已改文件(值) is not True:
        return None
    return 已改文件条目(
        路径=值['path'],
        展示名=值['display'],
        增加=值['added'],
        删除=值['deleted'],
        二进制=值.get('binary') is True,
        过大=值.get('oversized') is True,
    )


def 读改动摘要(值:object)->改动摘要规格|None:
    '''校验并归一一条改动摘要，不合法时返回 None。
    文件表逐行读成条目，任何一行不合法整份都算不合法。'''
    if 是否改动摘要(值) is not True:
        return None
    文件表=[]
    for 文件 in 值['files']:
        条目=读已改文件(文件)
        文件表.append(条目)
    return 改动摘要规格(
        回合=值['turn'],
        文件表=tuple(文件表),
        合计=值['total'],
        增加=值['added'],
        删除=值['deleted'],
    )


def 读改动对比(值:object)->改动对比规格|None:
    '''校验并归一一份对比，不合法时返回 None。
    二进制与过大没有块表，前有与后有按原始记录给，
    文本对比逐块读成 对比块 与 对比行。'''
    if 是否改动对比(值) is not True:
        return None
    种类=值['kind']
    if 种类!='text':
        return 改动对比规格(
            路径=值['path'],展示名=值['display'],种类=种类,
            前有=False,后有=False,逐行超时=False,块表=(),
        )
    块表=[]
    for 块 in 值['hunks']:
        行表=[]
        for 行 in 块['lines']:
            行表.append(对比行(记号=行[0],文本=行[1:]))
        块表.append(对比块(
            旧起=块['oldStart'],旧行数=块['oldLines'],
            新起=块['newStart'],新行数=块['newLines'],
            行表=tuple(行表),
        ))
    return 改动对比规格(
        路径=值['path'],展示名=值['display'],种类='text',
        前有=值['before'],后有=值['after'],
        逐行超时=值['coarse'],块表=tuple(块表),
    )


def 改动摘要网址(会话标识:object,序号:object)->str:
    '一条宣告的摘要地址'
    return 已改文件路由+'?'+urlencode({
        'sessionId':str(会话标识),'seq':str(序号),
    })


def 改动对比网址(会话标识:object,序号:object,下标:object)->str:
    '所列文件的对比地址'
    return 改动对比路由+'?'+urlencode({
        'sessionId':str(会话标识),'seq':str(序号),'index':str(下标),
    })


def 已改文件网址(会话标识:object,序号:object,下标:object)->str:
    '已改文件的原生打开地址'
    return 改动打开路由+'?'+urlencode({
        'sessionId':str(会话标识),'seq':str(序号),'index':str(下标),
    })


def 改动审阅地址(坐标:审阅坐标)->str:
    '右侧边栏里这一轮审阅的资源地址'
    会话段=quote(坐标.会话标识,safe="-_.!~*'()")
    return (改动审阅地址前缀+会话段+'/'
        +str(坐标.序号)+'/'+str(坐标.回合号))


def 解析改动审阅地址(地址:object)->审阅坐标|None:
    '''从审阅地址读回坐标，别的地址返回 None。
    会话段里的百分号后面必须跟两个十六进制字符。'''
    if type(地址) is not str or not 地址.startswith(改动审阅地址前缀):
        return None
    段=地址[len(改动审阅地址前缀):].split('/')
    if len(段)!=3:
        return None
    会话段,序号段,回合段=段
    if 会话段=='':
        return None
    if 序号形态.match(序号段) is None:
        return None
    if 回合形态.match(回合段) is None:
        return None
    下标=0
    长度=len(会话段)
    while 下标<长度:
        if 会话段[下标]=='%':
            if 下标+2>=长度:
                return None
            十六=会话段[下标+1:下标+3]
            for 字 in 十六:
                if 字 not in 十六进制字符:
                    return None
            下标+=3
        else:
            下标+=1
    return 审阅坐标(
        会话标识=unquote(会话段),
        序号=int(序号段),
        回合号=int(回合段),
    )
