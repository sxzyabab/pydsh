'''一场会话的反馈表面：消息列表和对话框，以及两边的提交去向'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .控制器 import 消息反馈控制器,动作结果
lazy from .对话框 import 反馈对话框控制器,反馈目标
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['反馈表面']


class 反馈表面:
    '支撑一场会话的每个反馈入口'
    def __init__(自身,上下文:上下文,会话标识:object):
        '消息目标走评分，会话目标走 sessionFeedback'
        自身.上下文=上下文
        自身.会话标识=会话标识
        自身.反馈=消息反馈控制器(上下文.messageFeedback,会话标识,上下文)
        自身.对话框=反馈对话框控制器(上下文,自身.路由)

    def 路由(自身,目标:反馈目标,条目:dict)->动作结果:
        '按打开时的目标把这一次提交送出去'
        if 目标.种类=='message':
            return 自身.反馈.评分(目标.消息标识,目标.评价,条目)
        请求={'sessionId':自身.会话标识}
        请求.update(条目)
        载体=自身.上下文.sessionFeedback.record(请求)
        if 载体['ok']:
            return 动作结果(成功=True)
        return 动作结果(成功=False,失败码=载体['error']['code'])

    def 拆除(自身):
        '丢掉消息层和对话框'
        自身.反馈.拆除()
        自身.对话框.拆除()
