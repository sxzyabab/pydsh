'侧边会话的系统提示词策略：只在侧边会话里说一次只读默认，别的会话里一个字也不占'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['策略段名','策略段文本','登记侧边策略']

策略段名='sidechat:policy'#段名是跨包身份，保持原文

策略段文本=(
    '这是一场从主对话分出来的侧边对话，继承到上面的位置为止。'
    '这里说的话和工具调用不会写回主对话，但工作区里的改动两边都看得见。'
    '默认按只读方式查看，直接回答用户的边问；除非用户明确要求，否则不要改文件，也不要执行会改变状态的命令。'
)


def 登记侧边策略(上下文:上下文)->object:
    '按 PLAN_POLICY 之后的位置挂一段策略。文本在装配时求值一次'
    def 策略(装配上下文:object)->str:
        '只有本场是侧边会话时才交正文'
        智能体=装配上下文.get('agent') if isinstance(装配上下文,dict) else None
        if 智能体 is None:
            return ''
        if 上下文.sessionProjections.状态(智能体.session,'sidechatSide') is None:
            return ''
        return 策略段文本

    return 上下文.systemPrompt.段落({
        'name':策略段名,
        'order':上下文.systemPrompt.获取段落顺序('PLAN_POLICY')+2,
        'text':策略,
    })
