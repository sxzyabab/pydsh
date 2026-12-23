from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os
from ...依赖.schemastery import 字典字段,字符串字段,列表字段,数字字段
from ..子智能体 import 无启动能力,工作目录工具,子智能体能力,子智能体启动请求
from ..子智能体 import 子智能体配置非法
from .运行 import 启动sdk运行,默认关闭超时毫秒,默认处置eof宽限毫秒,默认处置宽限毫秒
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .运行 import sdk运行

__all__=['子智能体_dsh_sdk插件']

配置=字典字段(字典结构={
    'providerName':字符串字段(默认值='dsh-sdk'),
    'profile':字符串字段(默认值='sdk'),
    'patches':列表字段(字符串字段(),默认值=[]),
    'dshHome':字符串字段(),#必填
    'cwd':字符串字段(),
    'provider':字符串字段(默认值='deepseek-official'),
    'model':字符串字段(默认值='deepseek-v4-flash'),
    'maxTokens':数字字段(),
    'env':字典字段(键值结构=(字符串字段(),字符串字段()),默认值={}),
    'shutdownTimeoutMs':数字字段(默认值=默认关闭超时毫秒),
    'disposeEofGraceMs':数字字段(默认值=默认处置eof宽限毫秒),
    'disposeGraceMs':数字字段(默认值=默认处置宽限毫秒),
})

class dshSdk提供方:
    '进程外 SDK 子体；不继承父对话'
    def __init__(自身,提供方名:str,规格:dict):
        '记下提供方名、能力与运行规格。规格为 dict'
        自身.名称=提供方名
        自身.能力=子智能体能力(True,False,False,False,False)#只支持路由选项
        自身.继承父上下文=False
        自身._规格=规格

    def 启动(自身,请求:子智能体启动请求)->sdk运行:
        '启动 SDK 一次性跑。工作目录来自服务；推理力度按请求覆盖实例默认'
        规格=dict(自身._规格)
        规格['cwd']=工作目录工具.断言可用('subagent-dsh-sdk','child cwd',请求.工作目录)
        选项=请求.智能体选项 if 请求.智能体选项 is not None else {}
        if type(选项) is dict:
            if 'provider' in 选项 and 选项['provider'] is not None:
                规格['provider']=选项['provider']
            if 'model' in 选项 and 选项['model'] is not None:
                规格['model']=选项['model']
            if 'reasoningEffort' in 选项 and 选项['reasoningEffort'] is not None:
                规格['reasoningEffort']=选项['reasoningEffort']
            if 'maxTokens' in 选项 and 选项['maxTokens'] is not None:
                规格['maxTokens']=选项['maxTokens']
        return 启动sdk运行(请求,规格)

class 子智能体_dsh_sdk插件:
    '加载 SDK 提供方。配置为 dict'
    依赖=['subagents']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        家=str(配置值['dshHome'] if 'dshHome' in 配置值 else '').strip()#PYDSH_HOME
        if len(家)==0:
            raise 子智能体配置非法('subagent-dsh-sdk: 必须提供 dshHome')
        if not os.path.isabs(家):
            raise 子智能体配置非法('subagent-dsh-sdk: dshHome 必须是绝对路径')
        提供方名=配置值['providerName'] if 'providerName' in 配置值 else 'dsh-sdk'
        规格=dict(配置值)
        规格['dshHome']=家
        上下文.subagents.登记提供方(dshSdk提供方(提供方名,规格))

default=子智能体_dsh_sdk插件
