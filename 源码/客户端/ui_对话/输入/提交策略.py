'撰写器提交策略。忙碌回车偏好在这里，投递窗口仍归宿主和智能体'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..提交设置 import 忙碌回车字段,默认忙碌回车行为
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['提交策略工具','提交策略','默认忙碌回车行为']


class 提交策略工具:
    '忙碌回车偏好的换算'

    @staticmethod
    def 解析提交方式(偏好:str,运行中:bool,手势:str,可插话:bool)->str:
        '空闲或不能插话时一律排队。回车用手势偏好，加速键用另一行为'
        if (not 运行中) or (not 可插话):
            return 'queue'
        if 手势=='enter':
            return 偏好
        if 偏好=='queue':
            return 'steer'
        return 'queue'


class 提交策略:
    '设置行和撰写器栏共用的忙碌回车偏好'
    def __init__(自身,上下文:上下文,宿主:object=None):
        '有配置表就订阅并采用当前值'
        自身.上下文=上下文
        自身.值=默认忙碌回车行为
        自身.宿主=宿主
        自身.退订=None
        if 宿主 is not None:
            自身.退订=自身.上下文.configForms.订变化(自身.采纳)
            自身.采纳()

    def 读快照(自身)->str:
        '当前忙碌回车行为'
        return 自身.值

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播('conversation/busy-enter-changed')

    def 释放(自身):
        '拆掉偏好订阅'
        if 自身.退订 is not None:
            自身.退订()
            自身.退订=None

    def 设置忙碌回车(自身,行为:str):
        '先发布活值，再写耐久设置'
        if 自身.值==行为:
            return
        自身.值=行为
        自身.变了()
        if 自身.宿主 is not None:
            自身.宿主.set(忙碌回车字段,行为)

    def 采纳(自身):
        '采用作用域里已接受的耐久值，不写回'
        节=自身.宿主.已接受值()
        if 节 is None:
            return
        if 自身.值==节['busyEnter']:
            return
        自身.值=节['busyEnter']
        自身.变了()

    def setBusyEnter(自身,行为:str):
        '登记面仍用上游方法名'
        自身.设置忙碌回车(行为)

    def dispose(自身):
        '登记面仍用上游方法名'
        自身.释放()

