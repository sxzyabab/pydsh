'已声明交付文件的地址、会话日志声明校验，与宿主桌面元数据的形状'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import urlencode

__all__=[
    '呈现打开路径','呈现宿主路径','呈现打开路由','呈现宿主路由',
    '已呈现文件','已呈现数据','已呈现宿主',
    '读已呈现文件','读已呈现数据','读已呈现宿主',
    '是否已呈现宿主','是否已呈现文件','已呈现文件网址','是否已呈现数据',
    '路径末段',
]

呈现打开路径='/api/present.open'
呈现宿主路径='/api/present.host'
呈现打开路由=呈现打开路径[1:]
呈现宿主路由=呈现宿主路径[1:]

已知文件管理器=('finder','explorer','directory')


@数据类(frozen=True)
class 已呈现文件:
    '''会话日志里的一条交付文件声明。
    description 缺席时 说明 是 None，路径保留声明里的原拼写。'''
    路径:str
    说明:str|None


@数据类(frozen=True)
class 已呈现数据:
    '''deliverables/presented 事件的载荷。
    回合从 1 起，调用标识是发起这次交付的工具调用，
    文件表保持日志里的顺序，下标由它决定。'''
    回合:int
    调用标识:str
    文件表:tuple


@数据类(frozen=True)
class 已呈现宿主:
    '''宿主桌面元数据。
    fileManager 缺席时 文件管理器 是 None，
    已知值是 finder、explorer 与 directory。'''
    名称:str
    可用:bool
    文件管理器:str|None


def 读已呈现宿主(值:object)->已呈现宿主|None:
    '''校验并归一经 HTTP 收到的桌面元数据。
    不是 dict、名称不是字符串、可用不是布尔、
    或文件管理器不是 None 与已知值时返回 None。'''
    if type(值) is not dict:
        return None
    if 'name' not in 值 or 'available' not in 值:
        return None
    if type(值['name']) is not str or type(值['available']) is not bool:
        return None
    管理器=None
    if 'fileManager' in 值:
        管理器=值['fileManager']
        if 管理器 is not None and 管理器 not in 已知文件管理器:
            return None
    return 已呈现宿主(
        名称=值['name'],可用=值['available'],文件管理器=管理器)


def 是否已呈现宿主(值:object)->bool:
    '桌面元数据齐全，文件管理器是已知值或缺席'
    宿主=读已呈现宿主(值)
    return 宿主 is not None


def 读已呈现文件(值:object)->已呈现文件|None:
    '''校验并归一从会话日志读出的一条文件声明。
    不是 dict、路径不是非空白字符串、
    或说明存在但不是字符串时返回 None。'''
    if type(值) is not dict:
        return None
    if 'path' not in 值:
        return None
    路径=值['path']
    if type(路径) is not str or len(路径.strip())==0:
        return None
    说明=None
    if 'description' in 值:
        说明=值['description']
        if type(说明) is not str:
            return None
    return 已呈现文件(路径=路径,说明=说明)


def 是否已呈现文件(值:object)->bool:
    '路径非空白，说明缺席或是字符串'
    文件=读已呈现文件(值)
    return 文件 is not None


def 读已呈现数据(值:object)->已呈现数据|None:
    '''校验并归一交付事件的载荷。
    回合必须是从 1 起的整数（不是布尔），
    调用标识必须是非空字符串，文件表必须是列表，
    否则返回 None。'''
    if type(值) is not dict:
        return None
    if 'turn' not in 值 or 'callId' not in 值 or 'files' not in 值:
        return None
    回合=值['turn']
    调用=值['callId']
    文件表=值['files']
    if type(回合) is not int or 回合<1:
        return None
    if type(调用) is not str or len(调用)==0:
        return None
    if type(文件表) is not list:
        return None
    return 已呈现数据(回合=回合,调用标识=调用,文件表=tuple(文件表))


def 是否已呈现数据(值:object)->bool:
    '交付事件的回合、调用和文件表齐全'
    数据=读已呈现数据(值)
    return 数据 is not None


def 已呈现文件网址(会话标识:object,序号:object,下标:object)->str:
    '已声明文件的文档相对打开地址'
    return 呈现打开路由+'?'+urlencode({
        'sessionId':str(会话标识),
        'seq':str(序号),
        'index':str(下标),
    })


def 路径末段(路径:str)->str:
    '最后一段，没有分隔符则整串'
    斜杠=路径.rfind('/')
    反斜杠=路径.rfind('\\')
    位置=斜杠 if 斜杠>反斜杠 else 反斜杠
    if 位置<0:
        return 路径
    return 路径[位置+1:]
