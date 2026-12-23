from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字典字段,字符串字段
from ..子智能体 import 子智能体能力,可续运行创建规格,可续运行创建请求
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['子智能体_fork插件']

配置=字典字段(字典结构={'providerName':字符串字段(默认值='fork')})

def 已完成回合前缀(父智能体:object)->list:
    '父已完成回合前的事件前缀。活序号等于数组下标，切片含最后一条 turn/end'
    事件列表=父智能体.session.snapshotEvents()
    最后结束=None
    for 索引 in range(len(事件列表)-1,-1,-1):
        事件=事件列表[索引]
        类型=事件.类型
        if 类型=='turn/end':
            最后结束=事件
            break
    if 最后结束 is None:
        return []
    序号=最后结束.序号
    return 事件列表[:序号+1]

class 进程内分叉提供方:
    '用父已完成回合前缀种子化子体'
    def __init__(自身,提供方名:str):
        '记下提供方名与能力'
        自身.名称=提供方名
        自身.能力=子智能体能力(True,True,True,True,True)
        自身.继承父上下文=True

    def 准备可续运行(自身,请求:可续运行创建请求)->可续运行创建规格:
        '准备可续运行分叉规格'
        种子=已完成回合前缀(请求.父智能体)
        if len(种子)==0:
            return 可续运行创建规格()
        return 可续运行创建规格(tuple(种子))

class 子智能体_fork插件:
    '加载 fork 提供方。配置为 dict'
    依赖=['subagents']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        提供方名=配置值['providerName'] if 'providerName' in 配置值 else 'fork'
        上下文.subagents.登记提供方(进程内分叉提供方(提供方名))

default=子智能体_fork插件
