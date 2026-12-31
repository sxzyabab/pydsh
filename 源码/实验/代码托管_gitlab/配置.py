'GitLab 提供方的部署配置：glab 可执行文件、服务宿主与读取缓存限额'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...工具.超时 import 定时器延迟上限毫秒

__all__=['gitlab配置','gitlab限额','默认命令','默认宿主','默认超时毫秒']

默认命令='glab'
默认宿主=('gitlab.com',)
默认超时毫秒=30000
默认输出字节=8388608
默认评审线程=1000
默认提交数=250
默认状态批=2
默认并发=4
默认缓存字节=16777216
宿主正则=re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*(:[0-9]+)?$',re.I)


@数据类(frozen=True)
class gitlab限额:
    '校验后的 GitLab 读取与缓存限额'
    最大输出字节:int
    最大评审线程:int
    最大提交数:int
    状态批大小:int
    最大并发请求:int
    最大缓存版本字节:int


class gitlab配置(BaseModel):
    'GitLab 提供方的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    命令:str=Field(默认命令,alias='glabCommand',min_length=1,description='glab 可执行名或路径')
    宿主:tuple[str,...]=Field(默认宿主,alias='hosts',min_length=1,description='认作 GitLab 的主机名，可带端口')
    超时毫秒:int=Field(默认超时毫秒,alias='timeoutMs',gt=0,le=定时器延迟上限毫秒,description='一次 glab 调用的墙钟上限')
    最大输出字节:int=Field(默认输出字节,alias='maxOutputBytes',gt=0,description='一路输出的收集上限')
    最大评审线程:int=Field(默认评审线程,alias='maxReviewThreads',gt=0,description='一次读到的评审讨论上限')
    最大提交数:int=Field(默认提交数,alias='maxCommits',gt=0,description='一次读到的提交上限')
    状态批大小:int=Field(默认状态批,alias='statusBatchSize',gt=0,description='一批查多少个状态')
    最大并发请求:int=Field(默认并发,alias='maxConcurrentRequests',gt=0,description='同时在飞的请求数')
    最大缓存版本字节:int=Field(默认缓存字节,alias='maxCachedVersionBytes',gt=0,description='版本缓存占用的字节上限')

    @field_validator('命令')
    @classmethod
    def 核对命令(类,待验:str)->str:
        '空白命令会在拉起时才失败，加载期就拒掉'
        if len(待验.strip())==0:
            raise ValueError('glabCommand 不能为空')
        return 待验

    @field_validator('宿主')
    @classmethod
    def 核对宿主(类,待验:tuple)->tuple:
        '每个主机名都要能进 URL 的主机位'
        for 一项 in 待验:
            if 宿主正则.fullmatch(一项) is None:
                raise ValueError('invalid host '+一项)
        return 待验

    def 转限额(自身)->gitlab限额:
        '读侧要的六项上限收成一份冻结值'
        return gitlab限额(
            自身.最大输出字节,自身.最大评审线程,自身.最大提交数,
            自身.状态批大小,自身.最大并发请求,自身.最大缓存版本字节,
        )
