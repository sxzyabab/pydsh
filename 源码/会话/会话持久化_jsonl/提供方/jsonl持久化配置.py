'JSONL 持久化配置：根目录、压缩模式、冷读缓存与写批延迟'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...会话持久化 import 默认冷读缓存容量,默认写批最大延迟毫秒,写批延迟上限毫秒
lazy from ..格式.格式 import 默认压缩

__all__=['jsonl持久化配置']


class jsonl持久化配置(BaseModel):
    '会话文件放在哪，以及怎么压缩、冷读缓存多大、写批最多等多久'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    根目录:str=Field(alias='root',description='会话文件根目录')
    压缩:str=Field(默认压缩,alias='compression',min_length=1,description='帧压缩方式')
    冷读容量:int=Field(默认冷读缓存容量,alias='preparedSessionCacheSize',ge=1,description='冷读会话缓存容量')
    写批延迟:int=Field(默认写批最大延迟毫秒,alias='writeBatchMaxDelayMs',ge=1,le=写批延迟上限毫秒,description='写批最多等多久')

    @field_validator('根目录')
    @classmethod
    def 核对根目录(类,待验:str)->str:
        '空白根目录到落盘时才失败，加载期就拒掉'
        if len(待验.strip())==0:
            raise ValueError('root 必填')
        return 待验
