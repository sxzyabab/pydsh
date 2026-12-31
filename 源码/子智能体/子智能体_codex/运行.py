from __future__ import annotations
lazy from .异常 import codex子体错误
lazy from ..子智能体 import 子智能体启动请求

默认处置宽限毫秒=3000

def 启动codex运行(请求:子智能体启动请求,规格:dict):
    '驱动 @openai/codex app-server。Python 侧待官方包绑定'
    try:
        import openai
    except ImportError as 错误:
        raise codex子体错误('subagent-codex: 需要 @openai/codex Python 包：'+str(错误))
    raise codex子体错误('subagent-codex: Python 中尚未实现 Codex app-server 线路驱动')

__all__=['默认处置宽限毫秒','启动codex运行']
