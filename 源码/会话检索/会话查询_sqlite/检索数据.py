'检索配置、游标载荷、命中与页的数据形态，以及配置解析与错误构造'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ..会话查询 import (
    会话查询错误,会话查询索引失败,会话查询游标非法,会话查询读取窗口上限,会话查询默认持久检查并发,
)
from .模式 import 日志模式
from .查询 import SQLITE最大页限制
from .常量 import 会话查询sqlite默认页限制,会话查询sqlite最大页限制,会话查询sqlite摘要码点

__all__=[
    '检索配置','游标载荷','事件命中','会话命中','检索页',
    '错误详情','配置非法','索引已关闭','非法游标','解析配置',
]

@数据类(frozen=True)
class 检索配置:
    '跑起来之后的检索配置。缺键已按包默认补上'
    路径:str
    打开时机:str
    日志方式:str
    默认页限制:int
    最大页限制:int
    摘要码点:int
    读取窗口上限:int
    持久检查并发:int

    def 转字典(自身)->dict:
        '交给会话查询基类时按原键组回'
        return {
            'path':自身.路径,'openAt':自身.打开时机,'journalMode':自身.日志方式,
            'defaultLimit':自身.默认页限制,'maxLimit':自身.最大页限制,
            'snippetChars':自身.摘要码点,'readWindowMax':自身.读取窗口上限,
            'persistedInspectConcurrency':自身.持久检查并发,
        }

@数据类(frozen=True)
class 游标载荷:
    '一页检索的不透明游标。编码成游标字符串前再组回字典'
    版本:int
    实例:str
    范围:str
    指纹:str
    世代:str
    偏移:int

    def 转字典(自身)->dict:
        '编码游标前按原键组回'
        return {
            'version':自身.版本,'instance':自身.实例,'scope':自身.范围,
            'fingerprint':自身.指纹,'generation':自身.世代,'offset':自身.偏移,
        }

@数据类(frozen=True)
class 事件命中:
    '一条事件检索命中。type 是事件类型'
    会话号:str
    序号:int
    类型:str
    时间:object
    表面:str
    摘要:str

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        return {
            'sessionId':自身.会话号,'seq':自身.序号,'type':自身.类型,
            'time':自身.时间,'surface':自身.表面,'snippet':自身.摘要,
        }

@数据类(frozen=True)
class 会话命中:
    '一条会话检索命中'
    会话头:dict
    是否活会话:bool
    已持久:bool
    最佳命中:事件命中

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        return {
            'header':自身.会话头,'live':自身.是否活会话,'persisted':自身.已持久,
            'bestMatch':自身.最佳命中.转字典(),
        }

@数据类(frozen=True)
class 检索页:
    '一页检索结果。有下一页才写 nextCursor，事件页才写 session'
    条目:list
    下一游标:object=None
    有下一游标:bool=False
    会话头:object=None
    带会话头:bool=False

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        结果={'items':[条目.转字典() for 条目 in 自身.条目]}
        if 自身.有下一游标:
            结果['nextCursor']=自身.下一游标
        if 自身.带会话头:
            结果['session']=自身.会话头
        return 结果

def 错误详情(错误:object)->str:
    '错误消息'
    return 错误 if isinstance(错误,str) else (错误.args[0] if isinstance(错误,BaseException) and len(错误.args)>0 else '未知错误')

def 配置非法(细节:str)->会话查询错误:
    '非法配置'
    return 会话查询错误(f'session-search SQLite 配置：{细节}')

def 索引已关闭()->会话查询索引失败:
    '索引已关闭'
    return 会话查询索引失败('session-search SQLite 索引已关闭')

def 非法游标(原因:object)->会话查询游标非法:
    '非法游标'
    return 会话查询游标非法('session-search 游标非法',原因=原因)

def 解析配置(配置:dict)->检索配置:
    '解析并校验运行时配置'
    # 缺键时用包默认值，非法值立刻拒绝
    解析结果=检索配置(
        配置['path'] if 'path' in 配置 else None,
        配置['openAt'] if 'openAt' in 配置 else 'startup',
        配置['journalMode'] if 'journalMode' in 配置 else 'wal',
        配置['defaultLimit'] if 'defaultLimit' in 配置 else 会话查询sqlite默认页限制,
        配置['maxLimit'] if 'maxLimit' in 配置 else 会话查询sqlite最大页限制,
        配置['snippetChars'] if 'snippetChars' in 配置 else 会话查询sqlite摘要码点,
        配置['readWindowMax'] if 'readWindowMax' in 配置 else 会话查询读取窗口上限,
        配置['persistedInspectConcurrency'] if 'persistedInspectConcurrency' in 配置 else 会话查询默认持久检查并发,
    )
    if (not isinstance(解析结果.路径,str)) or 解析结果.路径.strip()=='':
        raise 配置非法('path 不得为空白')
    if 解析结果.打开时机 not in ('startup','first-search','never'):
        raise 配置非法('不支持 openAt')
    if (not isinstance(解析结果.默认页限制,int)) or 解析结果.默认页限制<1 or 解析结果.默认页限制>SQLITE最大页限制:
        raise 配置非法(f'defaultLimit 必须是 1 到 {SQLITE最大页限制} 的整数')
    if (not isinstance(解析结果.最大页限制,int)) or 解析结果.最大页限制<1 or 解析结果.最大页限制>SQLITE最大页限制:
        raise 配置非法(f'maxLimit 必须是 1 到 {SQLITE最大页限制} 的整数')
    if (not isinstance(解析结果.摘要码点,int)) or 解析结果.摘要码点<1:
        raise 配置非法('snippetChars 必须是正整数')
    if (not isinstance(解析结果.读取窗口上限,int)) or 解析结果.读取窗口上限<0:
        raise 配置非法('readWindowMax 必须是非负整数')
    if (not isinstance(解析结果.持久检查并发,int)) or 解析结果.持久检查并发<1:
        raise 配置非法('persistedInspectConcurrency 必须是正整数')
    if 解析结果.默认页限制>解析结果.最大页限制:
        raise 配置非法('defaultLimit 必须小于或等于 maxLimit')
    if 解析结果.日志方式 not in 日志模式:
        raise 配置非法('不支持 journalMode')
    return 解析结果
