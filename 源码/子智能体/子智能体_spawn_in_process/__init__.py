from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字典字段,字符串字段
from ..子智能体 import 子智能体能力,可续运行创建规格,可续运行创建请求
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['子智能体_spawn_in_process插件']

配置=字典字段(字典结构={'providerName':字符串字段(默认值='spawn')})

class 进程内启动提供方:
    '新鲜子体；不继承父对话'
    def __init__(自身,提供方名:str):
        '记下提供方名与能力'
        自身.名称=提供方名
        自身.能力=子智能体能力(True,True,True,True,True)
        自身.继承父上下文=False

    def 准备可续运行(自身,请求:可续运行创建请求|None=None)->可续运行创建规格:
        '准备可续运行规格。没有种子'
        return 可续运行创建规格()

class 子智能体_spawn_in_process插件:
    '加载 spawn 提供方。配置为 dict'
    依赖=['subagents']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        提供方名=配置值['providerName'] if 'providerName' in 配置值 else 'spawn'
        上下文.subagents.登记提供方(进程内启动提供方(提供方名))

default=子智能体_spawn_in_process插件
