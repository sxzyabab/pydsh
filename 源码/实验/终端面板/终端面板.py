'把智能体终端开到用户看得到的侧栏里，并说明一旦用户开始输入就只能读'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .后端 import 侧栏终端后端
from .工具 import 登记用户终端工具
from .配置 import 配置,校验配置,终端面板部署
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['终端面板插件','说明','配置']

说明='用 terminal_open 打开的终端会出现在用户的侧栏里。用户可以看着它们并在里面输入；一旦用户在某个终端里输入过，你就只能读取它，此后 terminal_close 只把它从你的终端列表里去掉，它的 shell 和进程会继续为用户运行。把用户应该看到的长期进程放到可见终端里，例如开发服务器和监视器；需要立刻看到输出的短命令仍用 bash。这些终端里的命令在会话沙箱中运行，不能再请求更多访问；当某个命令被拒绝权限时，改用 bash 运行它。绝不要输入密码或一次性验证码；请用户在终端里自己输入。'

class 终端面板插件:
    '登记侧栏后端和提示。中央顺序表还没有 TOOL_PTY_PANEL，放在 TOOL_PTY 的 1700 之后'
    依赖=['terminals','terminalController','sandboxPolicy','tools','systemPrompt']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:终端面板部署|dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        if type(配置值) is not 终端面板部署:
            配置值=配置.校验数据(配置值)
        校验配置(配置值)
        上下文.terminals.登记后端(侧栏终端后端(上下文,配置值))
        上下文.systemPrompt.段落({
            'name':'tool:pty-panel',
            'order':1710,
            'text':说明,
        })
        if 配置值.读用户终端:
            登记用户终端工具(上下文,上下文.terminalController)

default=终端面板插件
