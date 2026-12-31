from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..子智能体 import 子智能体启动请求
lazy from ..子智能体 import 无启动能力,工作目录工具
lazy from .运行 import 启动acp运行
lazy from .配置 import acp配置
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['子智能体_acp插件','acp配置']


class acp提供方:
    '进程外 ACP 子体；不广告父侧启动能力'
    def __init__(自身,规格:acp配置):
        '记下提供方名、能力与运行规格'
        自身.名称=规格.提供方名
        自身.能力=无启动能力
        自身.继承父上下文=False
        自身._规格=规格

    def 启动(自身,请求:子智能体启动请求)->object:
        '启动 ACP 一次性跑。工作目录来自服务解析后的 request.cwd'
        规格={
            'command':自身._规格.command,
            'args':list(自身._规格.args),
            'permission':自身._规格.permission,
            'env':自身._规格.env,
            'disposeEofGraceMs':自身._规格.处置eof宽限毫秒,
            'disposeGraceMs':自身._规格.处置宽限毫秒,
            'cwd':工作目录工具.断言可用('subagent-acp','child cwd',请求.工作目录),
        }
        return 启动acp运行(请求,规格)


class 子智能体_acp插件:
    '加载 ACP 提供方'
    依赖=['subagents','subprocess']
    Config=acp配置

    def __init__(自身,上下文:上下文,配置值:acp配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        自身.上下文.subagents.登记提供方(acp提供方(自身.配置值))

default=子智能体_acp插件
