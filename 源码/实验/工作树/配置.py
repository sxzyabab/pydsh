'工作树服务的部署配置：检出池、命令与三处上限'
from __future__ import annotations
lazy import sys
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from .类型 import 工作树路径工具

__all__=['工作树配置','默认目录','默认名称前缀','默认git命令','默认python命令','默认超时毫秒','默认宽限毫秒','默认输出字节']

默认目录='.agents/worktrees'#源仓库内的相对检出池
默认名称前缀='worktree-'
默认git命令='git'#Git 2.45 或更新的可执行名
默认python命令=sys.executable#沙箱内分配目录用的解释器
默认超时毫秒=60_000
默认宽限毫秒=3_000
默认输出字节=65_536


class 工作树配置(BaseModel):
    '工作树服务的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    目录:str=Field(默认目录,alias='directory',description='源仓库内放检出的相对目录')
    名称前缀:str=Field(默认名称前缀,alias='namePrefix',description='没给名称时生成分支名用的前缀')
    git命令:str=Field(默认git命令,alias='gitCommand',min_length=1,description='git 可执行名或路径')
    python命令:str=Field(默认python命令,alias='pythonCommand',min_length=1,description='沙箱内分配目录用的解释器')
    超时毫秒:int=Field(默认超时毫秒,alias='timeoutMs',gt=0,le=定时器延迟上限毫秒,description='一条命令的墙钟上限')
    宽限毫秒:int=Field(默认宽限毫秒,alias='graceMs',gt=0,le=定时器延迟上限毫秒,description='关标准输入后留给进程的时间')
    输出字节:int=Field(默认输出字节,alias='maxOutputBytes',gt=0,description='一条命令收集的标准输出上限')

    @field_validator('目录')
    @classmethod
    def 核对目录(类,待验:str)->str:
        '检出池必须是不含点段的相对目录，否则会落到仓库外面'
        if not 工作树路径工具.是相对路径(待验):
            raise ValueError('directory 必须是不含点段的相对目录')
        return 待验

    @field_validator('名称前缀')
    @classmethod
    def 核对名称前缀(类,待验:str)->str:
        '前缀要和 UUID 拼成相对分支名，不能以短横开头'
        if 待验.startswith('-') or not 工作树路径工具.是相对路径(待验+'name'):
            raise ValueError('namePrefix 必须能生成相对分支名')
        return 待验
