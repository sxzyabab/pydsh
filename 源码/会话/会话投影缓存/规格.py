'session_projcache 域声明。这里是落盘 schema 模式，不是进程内的身份值对象'
lazy from typing import Any
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...存储.存储域 import 域声明,域表#域工厂

__all__=['检查点行','检查点身份','检查点记录','投影缓存域规格']


class 检查点行(BaseModel):
    '一行投影状态。val 是任意 JSON'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    版本:int=Field(alias='ver',description='状态版本')
    水位:int=Field(alias='seq',description='水位')
    值:Any=Field(alias='val',description='JSON 状态')


class 检查点身份(BaseModel):
    '检查点记录绑定的身份'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    格式代:int|None=Field(None,alias='formatVersion',description='可选格式代')
    创建时刻:int=Field(alias='createdAt',description='创建时刻')
    工作目录:str|None=Field(None,alias='cwd',description='可选 cwd')
    已播种:bool|None=Field(None,alias='isSeeded',description='可选播种')
    继承事件数:int|None=Field(None,alias='inheritedEventCount',description='可选继承切口')


class 检查点记录(BaseModel):
    '一条投影检查点记录'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    身份:检查点身份=Field(alias='identity',description='折叠身份')
    行表:dict[str,检查点行]=Field(alias='rows',description='投影键到行')


投影缓存域规格=域声明(
    名称='session_projcache',
    版本=7,
    表声明项=(('sessions',域表(检查点记录)),),
    布局='per-record',
    兼容版本=(3,4,5,6),#可读前代
    坏记录策略='backup-and-skip',#畸形记录旁路
)
