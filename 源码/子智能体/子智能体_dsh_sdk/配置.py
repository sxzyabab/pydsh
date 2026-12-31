'SDK 子智能体的部署配置：家目录、配置档、默认模型与三处超时'
from __future__ import annotations
lazy import os
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator

__all__=['sdk配置','默认关闭超时毫秒','默认处置eof宽限毫秒','默认处置宽限毫秒']

默认关闭超时毫秒=10000#等 SDK 自己退出的上限
默认处置eof宽限毫秒=6000#标准输入关闭后留给子体的时间
默认处置宽限毫秒=3000#强制拆除时留给子体的时间


class sdk配置(BaseModel):
    'dsh-sdk 提供方的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('dsh-sdk',alias='providerName',description='登记到 subagents 的提供方名')
    配置档:str=Field('sdk',alias='profile',min_length=1,description='子进程启动用的配置档')
    补丁:tuple[str,...]=Field((),alias='patches',description='叠加到配置档上的补丁文件，相对路径按本进程目录解析')
    家目录:str=Field(alias='dshHome',min_length=1,description='子运行时的家目录，必须是绝对路径')
    工作目录:str|None=Field(None,alias='cwd',description='子会话工作目录，缺席时用父会话的')
    提供方:str=Field('deepseek-official',alias='provider',description='子会话默认模型提供方')
    模型:str=Field('deepseek-v4-flash',alias='model',description='子会话默认模型')
    推理力度:str|None=Field(None,alias='reasoningEffort',description='子会话默认推理力度')
    最大令牌:int|None=Field(None,alias='maxTokens',gt=0,description='子会话单次请求的生成上限')
    环境:dict[str,str]=Field(default_factory=dict,alias='env',description='传给子进程的环境变量，给出时整份替换父环境')
    关闭超时毫秒:int=Field(默认关闭超时毫秒,alias='shutdownTimeoutMs',gt=0)
    处置eof宽限毫秒:int=Field(默认处置eof宽限毫秒,alias='disposeEofGraceMs',gt=0)
    处置宽限毫秒:int=Field(默认处置宽限毫秒,alias='disposeGraceMs',gt=0)

    @field_validator('家目录')
    @classmethod
    def 核对绝对路径(类,待验:str)->str:
        '家目录必须是绝对路径，否则子进程会在别处找配置'
        if not os.path.isabs(待验):
            raise ValueError('dshHome 必须是绝对路径')
        return 待验

    def 转启动选项(自身)->dict:
        '收成 SDK 认的启动选项。相对补丁按本进程目录绝对化，与 SDK 的 callerCwd 约定一致'
        return {
            'dshHome':自身.家目录,
            'env':自身.环境,
            'profile':自身.配置档,
            'patches':[os.path.abspath(补丁) for 补丁 in 自身.补丁],
            'shutdownTimeoutMs':自身.关闭超时毫秒,
            'disposeEofGraceMs':自身.处置eof宽限毫秒,
            'disposeGraceMs':自身.处置宽限毫秒,
        }
