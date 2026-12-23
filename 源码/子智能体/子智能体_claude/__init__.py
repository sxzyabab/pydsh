from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字典字段,字符串字段,数字字段
from ..子智能体 import 无启动能力,工作目录工具,子智能体启动请求
from .运行 import 启动claude运行,默认处置宽限毫秒
from . import (
    异常,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['子智能体_claude插件']

配置=字典字段(字典结构={
    'providerName':字符串字段(默认值='claude-code'),
    'permissionMode':字符串字段(默认值='dontAsk'),
    'disposeGraceMs':数字字段(默认值=默认处置宽限毫秒),
})

class claude提供方:
    '进程外 Claude Code 子体；不广告父侧启动能力'
    def __init__(自身,提供方名:str,规格:dict):
        '记下提供方名、能力与运行规格。规格为 dict'
        自身.名称=提供方名
        自身.能力=无启动能力
        自身.继承父上下文=False
        自身._规格=规格

    def 启动(自身,请求:子智能体启动请求)->object:
        '启动 Claude 一次性跑。工作目录来自服务解析后的 request.cwd'
        规格=dict(自身._规格)
        规格['cwd']=工作目录工具.断言可用('subagent-claude-code','child cwd',请求.工作目录)
        return 启动claude运行(请求,规格)

class 子智能体_claude插件:
    '加载 Claude 提供方。配置为 dict'
    依赖=['subagents','subprocess']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        提供方名=配置值['providerName'] if 'providerName' in 配置值 else 'claude-code'
        规格={
            'permissionMode':配置值['permissionMode'] if 'permissionMode' in 配置值 else 'dontAsk',
            'disposeGraceMs':配置值['disposeGraceMs'] if 'disposeGraceMs' in 配置值 else 默认处置宽限毫秒,
            'subprocess':上下文.subprocess,
        }
        上下文.subagents.登记提供方(claude提供方(提供方名,规格))

default=子智能体_claude插件
