'''独立于对话选择模型的任务的元数据与活偏好。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['任务声明','任务偏好']


@数据类(frozen=True)
class 任务声明:
    '''一个任务的设置键、译名，以及用户没有覆盖时的政策。

    rowId 是声明方插件的 Loader 行；省略表示用内建页面。'''
    标识:str
    名称:str
    默认模型:str#primary 跟随当前对话，auxiliary 跟随共用默认
    默认力度:str#lowest 用所选模型支持的最低等级，inherit 允许继承共用等级
    设置键:str=''
    行标识:str|None=None
    提示:str|None=None#history、fullAccess、sessionLog 之一，选现成的本地化文案

    def 去掉行标识(自身)->任务声明:
        '比较声明是否冲突时忽略行标识'
        return 任务声明(自身.标识,自身.名称,自身.默认模型,自身.默认力度,自身.设置键,None,自身.提示)


@数据类(frozen=True)
class 任务偏好:
    '一条任务独立 Loader 行里的活选择'
    模型:object=None#一对提供方与模型，或 auxiliary / primary
    推理力度:str|None=None
