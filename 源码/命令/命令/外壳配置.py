'命令解释器共用的配置形态：本地外壳的时限与输出预算'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field,model_validator
lazy from ...工具.超时 import 定时器延迟上限毫秒

__all__=['外壳配置','默认宽限毫秒','默认溢出字节']

默认宽限毫秒=3000
默认溢出字节=64*1024*1024


class 外壳配置(BaseModel):
    '本地外壳的时限与输出预算。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    工作目录:str|None=Field(None,alias='cwd',description='默认工作目录，省略用进程当前目录')
    超时毫秒:float=Field(120000,alias='timeoutMs',gt=0,description='一条命令的墙钟上限')
    最大超时毫秒:float=Field(600000,alias='maxTimeoutMs',gt=0,description='请求可以要到的超时上限')
    最大输出字节:float=Field(64000,alias='maxOutputBytes',gt=0,description='标准输出的收集上限')
    最大溢出字节:float=Field(默认溢出字节,alias='maxSpillBytes',gt=0,description='溢出文件的字节上限')
    宽限毫秒:float=Field(默认宽限毫秒,alias='graceMs',gt=0,description='关标准输入后留给进程的时间')

    @model_validator(mode='after')
    def 核对上限(自身)->外壳配置:
        '超时不能超过它自己的上限，宽限还要装得进定时器'
        if 自身.超时毫秒>自身.最大超时毫秒:
            raise ValueError('timeoutMs 不能大于 maxTimeoutMs')
        if 自身.宽限毫秒>定时器延迟上限毫秒:
            raise ValueError(f'graceMs 不能大于 {定时器延迟上限毫秒}')
        return 自身
