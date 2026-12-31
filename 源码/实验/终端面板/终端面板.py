'把智能体终端开到用户看得到的侧栏里，并说明一旦用户开始输入就只能读'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,TypedDict
lazy from .后端 import 侧栏终端后端
lazy from .配置 import 终端面板部署
lazy from ...会话.工具_会话控制 import 工具上下文不可用错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['终端面板插件','说明','终端面板部署']

说明='用 terminal_open 打开的终端会出现在用户的侧栏里。用户可以看着它们并在里面输入；一旦用户在某个终端里输入过，你就只能读取它，此后 terminal_close 只把它从你的终端列表里去掉，它的 shell 和进程会继续为用户运行。把用户应该看到的长期进程放到可见终端里，例如开发服务器和监视器；需要立刻看到输出的短命令仍用 bash。这些终端里的命令在会话沙箱中运行，不能再请求更多访问；当某个命令被拒绝权限时，改用 bash 运行它。绝不要输入密码或一次性验证码；请用户在终端里自己输入。'
子智能体拒绝='子智能体不能读取用户的终端，那些终端属于主对话；请把需要的内容报告给主智能体。'

class 终端清单出参(TypedDict):
    'user_terminal_list 的输出'
    text:str

class 终端面板插件:
    '登记侧栏后端和提示。中央顺序表还没有 TOOL_PTY_PANEL，放在 TOOL_PTY 的 1700 之后'
    依赖=['terminals','terminalController','sandboxPolicy','tools','systemPrompt']
    Config=终端面板部署

    def __init__(自身,上下文:上下文,配置值:终端面板部署):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        上下文.terminals.登记后端(侧栏终端后端(上下文,配置值))
        上下文.systemPrompt.段落(
            'tool:pty-panel',
            1710,
            说明,
        )
        if 配置值.读用户终端:
            控制器=上下文.terminalController

            def 渲染(_参数:object,值:终端清单出参)->list:
                '清单文本'
                return [{'type':'text','text':值.text}]

            @上下文.tools.登记(名称='pty_panel_list',描述='列出用户在这次对话里打开的终端。从这里读不到它们的屏幕。',渲染=渲染)
            def 执行(*,执行)->终端清单出参:
                '子智能体看不见用户旁边的终端'
                智能体=执行.智能体
                if 智能体 is None:
                    raise 工具上下文不可用错误('用户终端工具需要一个发起调用的智能体')
                头=智能体.session.请求头() if hasattr(智能体.session,'请求头') else None
                if isinstance(头,dict) and 头.get('origin')=='subagent':
                    raise 工具上下文不可用错误(子智能体拒绝)
                终端列表=控制器.list(智能体.id)
                if len(终端列表)==0:
                    文本='(没有用户终端)'
                else:
                    行=[]
                    for 终端 in 终端列表:
                        标题=终端.get('title') or ''
                        目录=终端.get('cwd') or ''
                        状态=终端.get('state') or 'unknown'
                        行.append(str(终端.get('id'))+' · '+标题+' · '+目录+' · '+状态)
                    文本='\n'.join(行)
                return 终端清单出参(文本)

default=终端面板插件
