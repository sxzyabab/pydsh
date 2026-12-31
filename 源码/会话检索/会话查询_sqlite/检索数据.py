'检索配置、游标载荷、命中与页的数据形态，以及配置解析与错误构造'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field,model_validator
lazy from ..会话查询 import (
    会话查询错误,会话查询索引失败,会话查询游标非法,会话查询读取窗口上限,会话查询默认持久检查并发,
)
lazy from .模式 import 日志模式
lazy from .查询 import SQLITE最大页限制
lazy from .常量 import 会话查询sqlite默认页限制,会话查询sqlite最大页限制,会话查询sqlite摘要码点

__all__=[
    '检索配置','游标载荷','事件命中','会话命中','检索页',
    '检索数据工具','配置非法',
]


class 检索配置(BaseModel):
    '跑起来之后的检索配置。缺席的键按包默认补上，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    路径:str=Field(alias='path',min_length=1,description='索引库文件的路径')
    打开时机:str=Field('startup',alias='openAt',description='何时打开索引：startup、first-search 或 never')
    日志方式:str=Field('wal',alias='journalMode',description='SQLite 日志模式')
    默认页限制:int=Field(会话查询sqlite默认页限制,alias='defaultLimit',ge=1,le=SQLITE最大页限制,description='默认页大小')
    最大页限制:int=Field(会话查询sqlite最大页限制,alias='maxLimit',ge=1,le=SQLITE最大页限制,description='允许的最大页大小')
    摘要码点:int=Field(会话查询sqlite摘要码点,alias='snippetChars',ge=1,description='摘要保留多少码点')
    读取窗口上限:int=Field(会话查询读取窗口上限,alias='readWindowMax',ge=0,description='一次读取的事件窗口上限')
    持久检查并发:int=Field(会话查询默认持久检查并发,alias='persistedInspectConcurrency',ge=1,description='持久会话对账的并发数')

    @model_validator(mode='after')
    def 核对组合(自身)->检索配置:
        '时机、日志方式与页大小之间还有约束'
        if 自身.打开时机 not in ('startup','first-search','never'):
            raise ValueError('不支持 openAt')
        if 自身.日志方式 not in 日志模式:
            raise ValueError('不支持 journalMode')
        if 自身.默认页限制>自身.最大页限制:
            raise ValueError('defaultLimit 必须小于或等于 maxLimit')
        return 自身

    def 转字典(自身)->dict:
        '交给会话查询基类时按原键组回'
        return 自身.model_dump(by_alias=True)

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

class 检索数据工具:
    '围绕检索错误消息与失败构造的操作'

    @staticmethod
    def 错误详情(错误:object)->str:
        '错误消息'
        return 错误 if isinstance(错误,str) else (错误.args[0] if isinstance(错误,BaseException) and len(错误.args)>0 else '未知错误')

    @staticmethod
    def 索引已关闭()->会话查询索引失败:
        '索引已关闭'
        return 会话查询索引失败('session-search SQLite 索引已关闭')

    @staticmethod
    def 非法游标(原因:object)->会话查询游标非法:
        '非法游标'
        return 会话查询游标非法('session-search 游标非法',原因=原因)

def 配置非法(细节:str)->会话查询错误:
    '非法配置'
    return 会话查询错误(f'session-search SQLite 配置：{细节}')
