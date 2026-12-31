'后台任务服务定义（ctx.jobs）'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .视图 import (
    任务状态,任务通道,终态,任务投影,任务输出摘要,任务输出分块,
    任务读取结果,任务偏移读取,任务事件,任务事件入口,
)
lazy from .归档准入 import 任务归档准入
lazy from .异常 import 任务错误
lazy from . import (
    异常,
    归档准入,
    类型,
    视图,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

class 任务注册表(服务):
    """抽象后台任务注册表。
    实现方必须兑现所有权围栏、先到先得结算与输出环语义
    """
    def __init__(自身,上下文:上下文):
        '以 jobs 名安装服务；抽象类不可直接实例化'
        if type(自身) is 任务注册表:
            raise 任务错误('@deepseek-ai/dsh-jobs 是抽象的任务登记缝；请改为加载实现，例如 @deepseek-ai/dsh-jobs-local')
        super().__init__(上下文,'jobs')
        任务归档准入.安装(上下文,自身)

    def 启动(自身,规格:dict)->str:
        '预检后启动并原子登记工作，返回签发的 <kind>-N 标识'
        raise NotImplementedError('任务注册表.启动')

    def 列出(自身,调用方:object=None)->list:
        '按登记顺序列出调用方可见与无主任务的新鲜投影'
        raise NotImplementedError('任务注册表.列出')

    def 获取(自身,标识:object,调用方:object=None)->任务投影:
        """投影一份任务且不移动游标。
        未知或外会话则抛错
        """
        raise NotImplementedError('任务注册表.获取')

    def 读取(自身,标识:object,调用方:object=None)->任务读取结果:
        '从模型游标消费输出环并推进到当前总量'
        raise NotImplementedError('任务注册表.读取')

    def 按偏移读取(自身,标识:object,起点:object,调用方:object=None)->任务偏移读取:
        '不移动模型游标，从绝对字节偏移读保留输出'
        raise NotImplementedError('任务注册表.按偏移读取')

    def 终止(自身,标识:object,调用方:object=None,原因:object=None)->str:
        """请求取消并标为 stopping。
        返回 requested 或 already-finished
        """
        raise NotImplementedError('任务注册表.终止')

    def 脱离(自身,标识:object,调用方:object=None):
        '''把前台附着的任务转入后台名册并宣布 detached。

        已经脱离时是无操作；未知或他人的任务抛错。'''
        raise NotImplementedError('任务注册表.脱离')

    def 等待(自身,标识:object,超时毫秒:object,调用方:object=None,信号:object=None)->任务投影:
        '等待结算或超时，不取消任务'
        raise NotImplementedError('任务注册表.等待')

    def 移除(自身,标识:object,调用方:object=None):
        '丢掉一条已结算记录并宣布 removed'
        raise NotImplementedError('任务注册表.移除')

    def 挂接控制器(自身,名称:object)->可调用:
        '挂接可读写并停止任务的控制器，返回拆除器'
        raise NotImplementedError('任务注册表.挂接控制器')

    @property
    def 事件(自身)->任务事件入口:
        '按订阅过滤的生命周期与输出事件流'
        raise NotImplementedError('任务注册表.事件')

__all__=[
    '异常','归档准入','类型','视图',
    '任务错误','任务注册表',
    '任务状态','任务通道','终态',
    '任务投影','任务输出摘要','任务输出分块',
    '任务读取结果','任务偏移读取','任务事件','任务事件入口',
]
default=任务注册表
