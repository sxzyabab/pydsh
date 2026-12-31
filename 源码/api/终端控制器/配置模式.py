'终端控制器的部署限额与可选壳剖面'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['终端控制器配置','壳剖面']

默认壳候选=('zsh','bash','fish','pwsh','powershell','cmd')#常见壳


class 壳剖面(BaseModel):
    '显式指定的壳：可执行路径、显示名与参数'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    路径:str=Field(alias='path',min_length=1,description='壳可执行文件的路径')
    名称:str=Field(alias='name',min_length=1,description='壳的显示名')
    参数:tuple[str,...]=Field((),alias='args',description='拉起壳时附加的参数')


class 终端控制器配置(BaseModel):
    '部署限额与可选壳剖面。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    壳:壳剖面|None=Field(None,alias='shell',description='显式壳剖面，省略交给执行环境')
    壳候选:tuple[str,...]=Field(默认壳候选,alias='shellCandidates',description='探测壳时的候选名')
    终端数上限:int=Field(8,alias='maxTerminals',gt=0,description='每个会话最多几个终端')
    列数上限:int=Field(500,alias='maxCols',ge=2,description='终端列数上限')
    行数上限:int=Field(200,alias='maxRows',gt=0,description='终端行数上限')
    回滚行数:int=Field(1000,alias='scrollback',ge=0,description='回滚缓冲保留多少行')
    缓冲字节:int=Field(2*1024*1024,alias='maxBufferedBytes',ge=1024,description='跟随缓冲的字节上限')
    输入字节:int=Field(64*1024,alias='maxInputBytes',gt=0,description='单次输入的字节上限')
    终止宽限毫秒:int=Field(1000,alias='disposeGraceMs',gt=0,description='终止终端时的宽限')
    无人超时毫秒:int=Field(7200000,alias='unattendedTimeoutMs',ge=0,description='无人附着多久后回收，0 表示不回收')
    活动轮询毫秒:int=Field(30000,alias='activityPollIntervalMs',gt=0,description='检查活动的轮询间隔')
    清理重试毫秒:int=Field(60000,alias='cleanupRetryMs',gt=0,description='清理失败后的重试间隔')

    def 转策略(自身)->dict:
        '运行时消费的限额字典。键名沿用线协议原文'
        return {
            'shell':None if 自身.壳 is None else 自身.壳.model_dump(by_alias=True),
            'shellCandidates':list(自身.壳候选),
            'maxTerminals':自身.终端数上限,
            'maxCols':自身.列数上限,
            'maxRows':自身.行数上限,
            'scrollback':自身.回滚行数,
            'maxBufferedBytes':自身.缓冲字节,
            'maxInputBytes':自身.输入字节,
            'disposeGraceMs':自身.终止宽限毫秒,
            'unattendedTimeoutMs':自身.无人超时毫秒,
            'activityPollIntervalMs':自身.活动轮询毫秒,
            'cleanupRetryMs':自身.清理重试毫秒,
        }
