from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from dataclasses import dataclass as 数据类
lazy from ...内核.工具 import 工具执行,线上键
lazy from ...内核.会话 import 会话标识
lazy from ..子智能体 import 子智能体错误
lazy from ..子智能体工具 import 工具子智能体错误,子智能体工具失败工具
lazy from ..子智能体 import 标记相邻智能体发消息工具
lazy from . import (
    列举智能体,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['子智能体控制工具插件']


@数据类(frozen=True)
class 投递确认:
    'send_message 的投递确认'
    消息标识:str

    def 转字典(自身)->dict:
        '写成线协议值'
        return {'messageId':自身.消息标识}


class 子智能体控制工具插件:
    '登记 `send_message` 工具'
    依赖=['tools','subagents']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 渲染(智能体标识:str,_值:object)->list:
            '渲染投递确认文本块'
            return [{'type':'text','text':'消息已投递给智能体 '+智能体标识}]

        @上下文.tools.登记(名称='send_message',渲染=渲染)
        def 投递(
            智能体标识:Annotated[str,线上键('agent_id'),'你的直接可续跑子体的智能体 id，或者当你自己是常驻可续跑子体时，你的直接父体的 id。'],
            消息:Annotated[str,线上键('message'),'要投递给该智能体的消息。'],
            *,
            执行:工具执行,
        )->投递确认:
            '''向一个智能体发送消息。

            正在工作的智能体在下一步收到它；空闲的智能体用它开始新回合。
            返回的是投递确认，不是该智能体的回答。
            '''
            if 执行.智能体 is None:
                raise 工具子智能体错误(
                    'send_message requires a calling agent (exec.agent was undefined)',
                    'NO_AGENT',
                )
            发送方=执行.智能体
            内容=[{'type':'text','text':消息}]
            try:
                消息标识=上下文.subagents.发送消息(
                    发送方,
                    会话标识(智能体标识),
                    内容,
                    {},
                )#收件箱已接受
            except 子智能体错误 as 错误:
                子智能体工具失败工具.作为工具失败(错误)
            return 投递确认(消息标识)

        #装饰器已登记并交回定义，这里只补相邻投递身份，不能再登记一次
        标记相邻智能体发消息工具(投递)


default=子智能体控制工具插件
