from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import 语言模型运行时
lazy from ...内核.会话 import 会话存储
lazy from ...会话.会话投影 import 会话投影注册表
lazy from ...内核.系统提示词 import 系统提示词
lazy from ...内核.工具 import 工具运行时
lazy from ...内核 import 工具注册表_原生 as 原生执行器
lazy from ...内核 import 工具注册表_ptc as 代码执行器
lazy from ...文件系统.本地文件系统 import 本地文件系统#目录测试要用的文件系统
lazy from ...会话.工作目录 import 工作目录插件 as 工作目录服务#真实目录所有者
lazy from ...内核.智能体 import 智能体注册表
lazy from ...内核.智能体循环 import 智能体循环
lazy from .收件箱 import 收件箱桩,占位收件箱
lazy from .模型 import 模型桩
lazy from .工作目录夹具 import 目录桩
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '挂载智能体循环测试依赖','测试架','挂载智能体循环测试架',
    '收件箱桩','占位收件箱','模型桩','目录桩','测试工具包插件',
]

def 挂载智能体循环测试依赖(上下文:上下文,选项:dict|None=None):
    """为 AgentLoop 测试挂载标准先决服务。

    故意不挂载 AgentLoop、也不注册适配器，使测试保留加载顺序与待测拓扑的控制权。
    上下文拥有每一个已挂载服务并负责释放。
    顺序：LLM、会话、会话投影、系统提示词、可选目录、工具运行时、执行器、智能体注册表
    """
    if 选项 is None:
        选项={}
    系统配置=选项.get('systemPrompt')
    上下文.启动插件(语言模型运行时)
    上下文.启动插件(会话存储)
    上下文.启动插件(会话投影注册表)
    上下文.启动插件(系统提示词,{} if 系统配置 is None else 系统配置)
    if 选项.get('workingDirectory'):#目录测试才挂真实目录
        if 上下文.获取服务('fs') is None:
            上下文.启动插件(本地文件系统)
        上下文.启动插件(工作目录服务)
    上下文.启动插件(工具运行时)#工具运行时不吃 mode，执行器才吃
    工具选项=选项.get('tools') or {}
    if 工具选项.get('mode')=='ptc':
        执行器配置={}#只转发并行上限
        if 工具选项.get('maxParallelSubCalls') is not None:
            执行器配置['maxParallelSubCalls']=工具选项['maxParallelSubCalls']
        上下文.启动插件(代码执行器,执行器配置 or None)
    else:
        上下文.启动插件(原生执行器)
    上下文.启动插件(智能体注册表)

class 测试架:
    '已挂上的生产循环。创建智能体，并认领它的收件箱'
    def __init__(自身,上下文:上下文):
        '上下文已经挂上智能体循环'
        自身.上下文=上下文

    def 创建(自身,标识:object,选项:dict|None=None,元:dict|None=None)->object:
        '创建这个上下文拥有的生产智能体和新会话'
        if 选项 is None:
            选项={}
        if 元 is None:
            元={}
        return 自身.上下文.agentLoop.创建(标识,选项,元)

    def 领取(自身,智能体:object,目标:object,轮次:object)->object:
        '经生产循环认领待处理消息'
        return 智能体.inbox.领取(目标,轮次)

def 挂载智能体循环测试架(上下文:上下文)->测试架:
    '挂上空的生产循环，返回测试架。先决服务要先挂好'
    上下文.启动插件(智能体循环,{'agents':[]})
    return 测试架(上下文)

class 测试工具包插件:
    '挂载先决服务（测试工具包通常由 harness 直接调用挂载函数）'
    依赖=[]

    def __init__(自身,上下文:上下文,选项:dict|None=None):
        '记下上下文与选项'
        自身.上下文=上下文
        自身.选项=选项

    def 初始化(自身):
        挂载智能体循环测试依赖(自身.上下文,自身.选项)

default=测试工具包插件
