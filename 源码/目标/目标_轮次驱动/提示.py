'目标轮次续跑提示渲染'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import json
if 仅类型检查:
    from ..目标 import 目标视图

__all__=('渲染目标轮次提示',)#仅中文公开名


def 渲染目标轮次提示(目标:目标视图,轮次:int)->list:
    '渲染保留在会话历史上的完整目标轮次指令'
    #标签是轮次结构；字段名保持原文
    正文=(
        '<goal_round>\n'
        f'目标：{json.dumps(目标.陈述,ensure_ascii=False)}\n'
        f'轮次：{轮次}/{目标.轮次上限}\n\n'
        '在同一会话中继续朝该目标工作。把当前工作区、'
        '工具结果和持久会话状态当作权威；去查看它们，不要假定'
        '先前的叙述仍然有效。做出具体进展并验证结果。在'
        '声称完成之前，收集整个目标已经达成的证据，读取当前'
        '目标，并把它标记为完成。如果仍有工作，把目标保持为活动以进入下一轮。在报告阻塞之前，遵循'
        '已配置的目标工具策略。\n'
        '</goal_round>'
    )
    return [{'type':'text','text':正文}]
