'''面向模型的 pwsh 工具。本构建没有登记 shell 后端，每次调用当场返回禁用提示，不启动进程。
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...内核.工具 import 线上键
lazy from .异常 import 持久命令错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=['powershell持久化插件','持久命令配置']

默认描述='在持久的 PowerShell shell 里运行命令。状态，包括当前目录和已导出的环境变量，会在这个智能体的各次调用之间保留。'#默认描述仍写持久 shell；模型实际看到的可用性只在禁用提示里
禁用提示='pwsh 工具已禁用：本构建没有登记 shell 后端，因此无法执行任何命令。不要重试；请改用文件、搜索和编辑工具。'


class 持久命令配置(BaseModel):
    'pwsh 工具的配置。shell 字段已随 PTY 后端去掉，只剩描述'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    description:str=Field(默认描述,description='面向模型的工具描述')

    @field_validator('description')
    @classmethod
    def 核对描述(类,待验:str)->str:
        '空白描述会让模型看不到这个工具的用途'
        if len(待验.strip())==0:
            raise ValueError('description 不能为空')
        return 待验


def 渲染(_参数:object,结果文本:str)->list:
    '原样文本块'
    return [{'type':'text','text':结果文本}]


def 登记持久命令(上下文:上下文,配置值:持久命令配置):
    '注册面向模型的 pwsh 工具。执行体一律抛禁用错误，不接任何执行环境'
    def 呈现调用(命令:str)->dict:
        '调用卡片标题是命令'
        return {'card':'terminal','title':命令}

    @上下文.tools.登记(
        名称='pwsh',
        描述=配置值.description,
        渲染=渲染,
        呈现调用=呈现调用,
    )
    def 执行(命令:Annotated[str,线上键('command'),'要执行的 PowerShell 命令。'])->str:
        '一律抛出禁用错误'
        raise 持久命令错误(禁用提示)


class powershell持久化插件:
    '注册一个 pwsh 工具；本构建下它只回答禁用提示'
    依赖=['tools']#不依赖 terminals，也不再依赖工作目录
    Config=持久命令配置

    def __init__(自身,上下文:上下文,配置值:持久命令配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记工具'
        登记持久命令(自身.上下文,自身.配置值)


default=powershell持久化插件
