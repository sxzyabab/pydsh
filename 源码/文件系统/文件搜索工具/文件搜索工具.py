'登记面向模型的 glob 与 grep。以前台参数跑打包的 ripgrep，不经 shell'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from . import (
    呈现,
    异常,
    搜索管道,
    检索,
    直接调用,
    通配,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '文件搜索配置','文件搜索工具插件',
    '呈现','异常','搜索管道','检索','直接调用','通配',
]


class 文件搜索配置(BaseModel):
    '搜索工具的开关与各路上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    glob开关:bool=Field(True,alias='glob',description='是否登记 glob 工具')
    grep开关:bool=Field(True,alias='grep',description='是否登记 grep 工具')
    超额抽样:bool=Field(alias='sampleOverCapGlobResults',description='超上限时是否抽样返回')
    通配最大结果数:int=Field(通配.通配最大结果数,alias='globMaxResults',ge=1,description='glob 最多返回几条')
    检索最大命中数:int=Field(检索.检索最大命中数,alias='grepMaxMatches',ge=1,description='grep 最多返回几条')
    检索最大行字节:int=Field(检索.检索最大行字节,alias='grepMaxLineBytes',ge=1,description='grep 单行最大字节')
    搜索元最大字节:int=Field(搜索管道.搜索元最大字节,alias='searchMetaMaxBytes',ge=1,description='搜索元数据的收集上限')
    原始输出最大字节:int=Field(搜索管道.原始输出最大字节,alias='rawOutputMaxBytes',ge=1,description='ripgrep 原始输出的收集上限')
    宽限毫秒:int=Field(搜索管道.搜索宽限毫秒,alias='graceMs',ge=1,le=定时器延迟上限毫秒,description='关标准输入后留给进程的时间')
    标准错误最大字节:int=Field(搜索管道.搜索标准错误最大字节,alias='stderrMaxBytes',ge=1,description='标准错误的收集上限')
    超时毫秒:int=Field(搜索管道.搜索超时毫秒,alias='timeoutMs',ge=1,description='一次搜索的墙钟上限')


class 文件搜索工具插件:
    """注册 glob 与 grep。配置在这里收成上限后交给两个工具。
    """
    依赖=['tools','systemPrompt','subprocess','workingDirectory']
    可选依赖=['spillStore']#超额结果存溢出存储；没有就只在警告里说明
    Config=文件搜索配置

    def __init__(自身,上下文:上下文,配置值:文件搜索配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        通配.通配工具.应用通配工具(上下文,通配.通配上限(
            配置值.超额抽样,
            配置值.通配最大结果数,
            配置值.搜索元最大字节,
            配置值.原始输出最大字节,
            配置值.宽限毫秒,
            配置值.标准错误最大字节,
            配置值.超时毫秒,
        ),配置值.glob开关)
        检索.检索工具.应用检索工具(上下文,检索.检索上限(
            配置值.检索最大命中数,
            配置值.检索最大行字节,
            配置值.搜索元最大字节,
            配置值.原始输出最大字节,
            配置值.宽限毫秒,
            配置值.标准错误最大字节,
            配置值.超时毫秒,
        ),配置值.grep开关)

default=文件搜索工具插件
