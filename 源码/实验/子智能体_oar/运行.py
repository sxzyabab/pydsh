'一次性 OAR 执行、根答复选择，以及本运行拥有的会话释放'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import threading,uuid
lazy from concurrent.futures import Future as 未来
lazy from ...内核.会话 import 会话标识
lazy from ...子智能体.子智能体 import 工作目录工具,跑结果工具
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from .环境 import 环境工具

线程=threading.Thread

__all__=['运行规格','运行工具']

失败建议=frozendict({
    'installation':'重试前请先安装并认证所选运行时。',
    'startup':'请检查运行时的安装、认证和启动设置。',
    'turn':'重试前请检查所选运行时及其账号。',
    'abort':'运行时没有接受中断；已请求拆除会话。',
    'dispose':'运行时可能仍在活动；开始另一个任务前请先检查它。',
})

class 运行失败(Exception):
    '带阶段和类别的 OAR 失败。消息会进入父侧诊断，保持英文'
    def __init__(自身,阶段:str,类别:str,原因:object=None):
        '拼出阶段、类别和建议'
        super().__init__('OAR 子智能体失败（阶段：'+阶段+'；类别：'+类别+'）。'+失败建议[阶段])
        自身.阶段=阶段
        自身.类别=类别
        自身.name='OarFailure'
        if 原因 is not None:
            自身.cause=原因
            自身.__cause__=原因

class 运行规格:
    '一个提供方实例拥有的已解析部署设置和运行时'
    def __init__(自身,运行时:object,环境:dict,启动参数:tuple,模型:str|None=None,力度:str|None=None,超时毫秒:int|None=None,出错:可调用|None=None):
        '记下运行时、显式环境和可选时限'
        自身.运行时=运行时
        自身.模型=模型
        自身.力度=力度
        自身.环境=环境
        自身.启动参数=启动参数
        自身.超时毫秒=超时毫秒
        自身.出错=出错

class 运行工具:
    'OAR 运行失败诊断与会话释放'
    @staticmethod
    def 报告失败(规格:运行规格,错误:object):
        '诊断观察者不能替换运行结果'
        try:
            if 规格.出错 is not None:
                规格.出错(错误,'error')
        except Exception:
            return

    @staticmethod
    def 释放会话(会话:object,规格:运行规格)->object:
        '释放失败改写成 dispose 阶段的运行失败'
        try:
            return 会话.dispose()
        except Exception as 错误:
            失败对象=运行失败('dispose','unknown',错误)
            运行工具.报告失败(规格,失败对象)
            raise 失败对象
