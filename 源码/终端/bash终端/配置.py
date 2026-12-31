'本地 PTY 后端经过校验的配置'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field,model_validator

__all__=['终端bash配置']


class 终端bash配置(BaseModel):
    '本地 PTY 后端的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    后端类型:str=Field('shell',alias='backendType',min_length=1,description='PTY 后端种类')
    命令解释器路径:str=Field('/bin/bash',alias='shellPath',min_length=1,description='要拉起的命令解释器')
    命令解释器参数:tuple[str,...]=Field(('--noprofile','--norc','-i'),alias='shellArgs',description='命令解释器的启动参数')
    行数:int=Field(40,alias='rows',ge=1,description='初始终端行数')
    列数:int=Field(160,alias='cols',ge=1,description='初始终端列数')
    回滚行数:int=Field(10000,alias='scrollbackLines',ge=1,description='回滚缓冲的行数上限')
    回滚最大字节:int=Field(4*1024*1024,alias='scrollbackMaxBytes',ge=1,description='回滚缓冲的字节上限')
    最大读取字节:int=Field(256*1024,alias='maxReadBytes',ge=1,description='一次读取的字节上限')
    轮询毫秒:int=Field(50,alias='pollIntervalMs',ge=1,description='就绪轮询的间隔')
    精确探测毫秒:int=Field(150,alias='exactProbeAfterMs',ge=1,description='多久之后改做精确探测')
    空闲静默毫秒:int=Field(3000,alias='idleSilenceMs',ge=1,description='静默多久算空闲')
    交接宽限毫秒:int=Field(500,alias='handoffGraceMs',ge=1,description='交接前留给进程的时间')
    超时毫秒:int=Field(30000,alias='timeoutMs',ge=1,description='一次等待的墙钟上限')
    拆除宽限毫秒:int=Field(3000,alias='disposeGraceMs',ge=1,description='拆除前留给进程的时间')

    @model_validator(mode='after')
    def 核对上下限(自身)->终端bash配置:
        '两个跨字段的上下限：读窗口不能超过回滚预算，宽限里要能跑完一轮轮询'
        if 自身.最大读取字节>自身.回滚最大字节:
            raise ValueError('maxReadBytes 不能大于 scrollbackMaxBytes')
        if 自身.交接宽限毫秒<自身.轮询毫秒:
            raise ValueError('handoffGraceMs 不能小于 pollIntervalMs，宽限里要能跑完一轮就绪轮询')
        return 自身
