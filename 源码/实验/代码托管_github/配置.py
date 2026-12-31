'GitHub 提供方的部署配置：gh 可执行文件、服务宿主与单次调用的两处限额'
from __future__ import annotations
lazy import re
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...工具.超时 import 定时器延迟上限毫秒

__all__=['github配置','默认命令','默认宿主','默认超时毫秒','默认输出字节']

默认命令='gh'
默认宿主=('github.com',)
默认超时毫秒=30000
默认输出字节=8388608
宿主正则=re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*(:[0-9]+)?$',re.I)


class github配置(BaseModel):
    'GitHub 提供方的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    命令:str=Field(默认命令,alias='ghCommand',min_length=1,description='gh 可执行名或路径')
    宿主:tuple[str,...]=Field(默认宿主,alias='hosts',min_length=1,description='认作 GitHub 的主机名，可带端口')
    超时毫秒:int=Field(默认超时毫秒,alias='timeoutMs',gt=0,le=定时器延迟上限毫秒,description='一次 gh 调用的墙钟上限')
    最大输出字节:int=Field(默认输出字节,alias='maxOutputBytes',gt=0,description='一路输出的收集上限')

    @field_validator('命令')
    @classmethod
    def 核对命令(类,待验:str)->str:
        '空白命令会在拉起时才失败，加载期就拒掉'
        if len(待验.strip())==0:
            raise ValueError('ghCommand 不能为空')
        return 待验

    @field_validator('宿主')
    @classmethod
    def 核对宿主(类,待验:tuple)->tuple:
        '每个主机名都要能进 URL 的主机位'
        for 一项 in 待验:
            if 宿主正则.fullmatch(一项) is None:
                raise ValueError('invalid host '+一项)
        return 待验
