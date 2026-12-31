'宿主运行器的常量、身份铸造与错误详情'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re,traceback
lazy from pydantic import BaseModel,ConfigDict,Field
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '包名','宿主运行器配置','前缀模式','缺省超时毫秒',
    '宿主运行工具',
]

包名='@deepseek-ai/dsh-cordis-host-runner'
前缀模式=re.compile(r'^[a-z]{3,6}\Z',re.ASCII)
缺省超时毫秒=5000


class 宿主运行器配置(BaseModel):
    '宿主运行器的超时。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    超时毫秒:int=Field(缺省超时毫秒,alias='vmTimeoutMs',ge=1,description='一次动态插件运行的墙钟上限')

class 宿主运行工具:
    '动态插件缺席判定、错误详情与尝试快照'

    @staticmethod
    def 缺席于(上下文:上下文,运行:object)->list:
        '已结算纤程仍缺席的服务名'
        if 运行.纤程 is None:
            return []
        return [服务名 for 服务名 in 运行.纤程.依赖表 if 上下文.获取服务(服务名,False) is None]

    @staticmethod
    def 缺席插件消息(标识:object)->str:
        '进程内找不到该动态插件'
        return f'本进程没有动态插件 "{标识}" —— 可能已被移除，或随 DSH 重启丢失'

    @staticmethod
    def 错误详情(错误:object)->dict:
        '抽出 message/stack 供转向与回执使用'
        if isinstance(错误,BaseException):
            消息=str(错误)
            if 消息=='':
                消息=type(错误).__name__
            详情={'message':消息}
            if 错误.__traceback__ is not None:
                详情['stack']=''.join(traceback.format_exception(错误))
            return 详情
        消息=getattr(错误,'message',None)
        if isinstance(消息,str):
            详情={'message':消息}
            栈=getattr(错误,'stack',None)
            if isinstance(栈,str):
                详情['stack']=栈
            return 详情
        return {'message':str(错误)}

    @staticmethod
    def 格式化错误详情(失败:object)->str:
        '给人看的失败文本'
        if type(失败) is dict:
            文='消息: '+失败['message']
            if 'stack' in 失败:
                文+='\n栈:\n'+失败['stack']
            return 文
        文='消息: '+str(失败.消息)
        if 失败.栈 is not None:
            文+='\n栈:\n'+失败.栈
        return 文

    @staticmethod
    def 克隆尝试(尝试:object)->dict:
        '快照用的尝试副本'
        return 尝试.转字典()
