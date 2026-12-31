'工作区注册表归档准入的 job 族：会话尚未结算的后台任务。归档只等它们自己结束'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.超时 import 定时器延迟上限毫秒
if 仅类型检查:
    from ...依赖.cordis import 上下文
class 任务归档准入:
    '用仍在运行或停止中的所属任务回答 workspace/session-activity，并在归档时等它们结束'
    def __init__(自身,上下文:上下文,注册表:object):
        '记住注册表与告警出口'
        自身.上下文=上下文
        自身.注册表=注册表

    @staticmethod
    def 安装(上下文:上下文,注册表:object):
        '登记两条工作区事件监听，存活期随注册表的纤程'
        准入=任务归档准入(上下文,注册表)
        上下文.监听('workspace/session-activity',准入.会话活动)
        上下文.监听('workspace/session-stop',准入.会话停止)

    def 会话活动(自身,载荷:dict,下一步:可调用)->object:
        '把本会话未结算任务并入活动列表。载荷是工作区事件字典'
        会话标识=载荷['sessionId']
        任务列表=自身.运行中任务(会话标识)
        其余项=下一步()
        if len(任务列表)==0:
            return 其余项
        条目=[]
        for 任务 in 任务列表:
            条目.append({'id':任务.标识,'label':任务.标签})
        本项={'kind':'job','items':条目}
        return [本项]+list(其余项)

    def 会话停止(自身,载荷:dict):
        '归档时等本会话仍活着的任务自己结束。等待失败只记警告，不打断其余任务'
        会话标识=载荷['sessionId']
        for 任务 in 自身.运行中任务(会话标识):
            try:
                当前=任务
                while 当前.是否未结算():
                    当前=自身.注册表.等待(当前.标识,定时器延迟上限毫秒,会话标识)
            except (TypeError,KeyError,ValueError,OSError,RuntimeError) as 错误:
                自身.上下文.日志.警告(f'jobs：归档 Session 时等待「{任务.标识}」失败：{错误}')

    def 运行中任务(自身,所有者:object)->list:
        '该会话拥有且尚未结算的任务；同一次列举里无主任务不属于任何人'
        结果=[]
        for 任务 in 自身.注册表.列出(所有者):
            if 任务.属于(所有者) and 任务.是否未结算():
                结果.append(任务)
        return 结果
