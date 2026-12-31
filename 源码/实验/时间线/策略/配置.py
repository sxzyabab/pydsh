'时间线配置。报告周期在整份对象上再查一次'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import Literal
lazy from pydantic import BaseModel,ConfigDict,Field,model_validator
lazy from .策略 import (
    分钟毫秒,提示上限,语言选项,进度精度选项,默认报告节奏间隔毫秒,默认报告节奏因子,策略工具)
lazy from .周期 import 报告节奏,一天毫秒
lazy from .默认 import 默认文案

__all__=['时间线配置','配置','实时配置']


class 时间线配置(BaseModel):
    '任务树、报告与侧栏的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    报告启用:bool=Field(True,alias='reportsEnabled',description='生成新的区间报告；关掉后已保存的报告还在')
    间隔毫秒:int=Field(
        默认报告节奏间隔毫秒,alias='intervalMs',ge=分钟毫秒,le=一天毫秒,
        description='两份报告之间至少经过的毫秒；恢复后补报过期的工作')
    汇总因子:tuple[float,...]=Field(
        默认报告节奏因子,alias='rollupFactors',max_length=4,
        description='逐层变长的周期比，可以是小数')
    语言:Literal['ui','en','zh-CN','ja','es','fr','de','ru','pt']=Field(
        'ui',alias='language',description='只影响任务树正文和后台摘要')
    进度小数:int=Field(2,alias='progressDecimals',ge=0,le=3,description='进度显示的小数位数')
    分段进度:bool=Field(True,alias='segmentedProgress',description='进度条按完成、进行、待开始、阻塞分段')
    允许待办:bool=Field(False,alias='allowTodo',description='预设里本来就有待办时仍允许使用待办')
    自动打开侧栏:bool=Field(True,alias='autoOpenSidebar',description='会话里出现第一棵任务树时打开侧栏')
    提醒步数:int=Field(24,alias='reminderIterations',ge=1,description='多少步没有成功的任务更新之后提醒')
    任务上限:int=Field(500,alias='maxTasks',ge=1,le=1000,description='一棵树里最多多少任务')
    树上限:int=Field(30,alias='maxTrees',ge=1,le=100,description='一个会话里最多多少棵树')
    并发上限:int=Field(2,alias='maxConcurrent',ge=1,le=8,description='同时最多几份报告请求')
    超时毫秒:int=Field(120000,alias='timeoutMs',ge=1,le=600000,description='一份报告请求最多等多久')
    响应字节上限:int=Field(65536,alias='maxResponseBytes',ge=1,le=1048576,description='一份报告回复最多收多少字节')
    报告令牌上限:int=Field(4096,alias='reportMaxTokens',ge=1,le=32768,description='一份报告回复的模型令牌上限')
    任务提示:str=Field(
        默认文案['taskPrompt'],alias='taskPrompt',max_length=提示上限,
        description='写在 timeline_tasks 工具说明里，不加进系统提示')
    摘要提示:str=Field(
        默认文案['summaryPrompt'],alias='summaryPrompt',min_length=1,max_length=提示上限,
        description='区间摘要和逐层汇总都用')
    层级提示:tuple[str,...]=Field(
        (),alias='levelPrompts',max_length=5,
        description='每一层可以再加一段要求，叠在总要求上面')

    @model_validator(mode='after')
    def 核对节奏(自身)->时间线配置:
        '周期必须严格递增，并且不超过七天'
        if not 报告节奏(自身.间隔毫秒,tuple(自身.汇总因子)).合法():
            raise ValueError('时间线报告周期必须递增，并且不超过七天')
        return 自身


配置=时间线配置


class 实时配置:
    '每次读取都向当前设置源要那份配置，避免把易变设置拷成快照'
    def __init__(自身,输入源:可调用,读取语言:可调用):
        '输入源是返回时间线配置模型的零参函数'
        自身.输入源=输入源
        自身.读取语言=读取语言

    def _读(自身,字段名:str)->object:
        '按字段名取；模型缺这个字段就失败，不拿另一个值顶上'
        输入=自身.输入源()
        if 字段名 not in type(输入).model_fields:
            raise KeyError(字段名)
        return getattr(输入,字段名)

    @property
    def 报告启用(自身)->bool:
        '是否还要生成新的区间报告'
        return 自身._读('报告启用')

    @property
    def 间隔毫秒(自身)->int:
        '两份报告之间至少经过的毫秒'
        return 自身._读('间隔毫秒')

    @property
    def 汇总因子(自身)->list:
        '逐层周期比。返回副本，避免调用方改到配置'
        return list(自身._读('汇总因子'))

    @property
    def 语言(自身)->str:
        '任务树和摘要的语言，ui 表示跟随界面'
        return 自身._读('语言')

    @property
    def 界面语言(自身)->str:
        '当前界面语言收成模型输出语言'
        return 策略工具.界面语言(自身.读取语言())

    @property
    def 进度小数(自身)->int:
        '进度显示的小数位数'
        return 自身._读('进度小数')

    @property
    def 允许待办(自身)->bool:
        '预设里的待办是否继续可用'
        return 自身._读('允许待办')

    @property
    def 自动打开侧栏(自身)->bool:
        '第一棵任务树出现时是否打开侧栏'
        return 自身._读('自动打开侧栏')

    @property
    def 提醒步数(自身)->int:
        '多少步没有任务更新之后提醒'
        return 自身._读('提醒步数')

    @property
    def 任务上限(自身)->int:
        '一棵树里最多多少任务'
        return 自身._读('任务上限')

    @property
    def 树上限(自身)->int:
        '一个会话里最多多少棵树'
        return 自身._读('树上限')

    @property
    def 并发上限(自身)->int:
        '同时最多几份报告请求'
        return 自身._读('并发上限')

    @property
    def 超时毫秒(自身)->int:
        '一份报告请求最多等多久'
        return 自身._读('超时毫秒')

    @property
    def 响应字节上限(自身)->int:
        '一份报告回复最多收多少字节'
        return 自身._读('响应字节上限')

    @property
    def 摘要提示(自身)->str:
        '所有层级共用的报告要求'
        return 自身._读('摘要提示')

    @property
    def 任务提示(自身)->str:
        '写在任务工具说明里的写作要求'
        return 自身._读('任务提示')

    @property
    def 报告令牌上限(自身)->int:
        '一份报告回复的令牌上限'
        return 自身._读('报告令牌上限')

    @property
    def 层级提示(自身)->list:
        '每一层额外的报告要求'
        return list(自身._读('层级提示'))
