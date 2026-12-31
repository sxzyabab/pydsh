'侧栏终端后端的等待阈值。静默时间必须能排得出等待原因'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field,model_validator
lazy from ...工具.超时 import 定时器延迟上限毫秒

__all__=['终端面板部署']


class 终端面板部署(BaseModel):
    '侧栏终端后端的部署设置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    后端类型:str=Field('shell',alias='backendType',min_length=1,description='终端注册表里的后端类型名')
    列数:int=Field(160,alias='cols',ge=2,le=定时器延迟上限毫秒,description='终端列数')
    行数:int=Field(40,alias='rows',ge=1,le=定时器延迟上限毫秒,description='终端行数')
    首选壳:tuple[str,...]=Field((),alias='preferredShells',description='优先尝试的壳')
    环境:dict[str,str]=Field(
        default_factory=lambda:{'PAGER':'cat','GIT_PAGER':'cat'},
        alias='environment',description='终端进程的环境变量')
    启动静默毫秒:int=Field(300,alias='startupSilenceMs',ge=1,le=定时器延迟上限毫秒,description='启动后多久没输出算静默')
    启动超时毫秒:int=Field(15000,alias='startupTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='启动阶段的截止')
    提示静默毫秒:int=Field(300,alias='promptSilenceMs',ge=1,le=定时器延迟上限毫秒,description='提示符阶段的静默阈值')
    探测间隔毫秒:int=Field(1000,alias='probeIntervalMs',ge=1,le=定时器延迟上限毫秒,description='探测的轮询间隔')
    空闲静默毫秒:int=Field(3000,alias='idleSilenceMs',ge=1,le=定时器延迟上限毫秒,description='空闲阶段的静默阈值')
    超时毫秒:int=Field(30000,alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次读取的截止')
    最大读字节:int=Field(256*1024,alias='maxReadBytes',ge=64,description='一次读取的字节上限')
    读用户终端:bool=Field(True,alias='readUserTerminals',description='是否暴露用户自己开的侧栏终端')

    @model_validator(mode='after')
    def 核对静默(自身)->终端面板部署:
        '三个静默必须各自不大于它后面的截止，否则等待原因永远排不出来'
        if 自身.提示静默毫秒>自身.空闲静默毫秒:
            raise ValueError('promptSilenceMs must not exceed idleSilenceMs')
        if 自身.空闲静默毫秒>自身.超时毫秒:
            raise ValueError('idleSilenceMs must not exceed timeoutMs')
        if 自身.启动静默毫秒>自身.启动超时毫秒:
            raise ValueError('startupSilenceMs must not exceed startupTimeoutMs')
        return 自身
