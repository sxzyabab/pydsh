from __future__ import annotations
lazy from .异常 import claude子体错误
lazy from ..子智能体 import 子智能体启动请求

默认处置宽限毫秒=3000

def 启动claude运行(请求:子智能体启动请求,规格:dict):
    '驱动官方 Claude Agent SDK。Python 侧待 anthropic SDK 绑定'
    try:
        import anthropic
    except ImportError as 错误:
        raise claude子体错误('subagent-claude: 需要 @anthropic-ai/claude-agent-sdk 的 Python 绑定：'+str(错误))
    raise claude子体错误('subagent-claude: Python 中尚未实现 Claude Agent SDK 驱动')

__all__=['默认处置宽限毫秒','启动claude运行']
