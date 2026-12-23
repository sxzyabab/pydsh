from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...内核.工具 import 工具定义工具
from ...内核.会话 import 会话标识
from ..子智能体 import 子智能体错误
from ..子智能体工具 import 工具子智能体错误,作为工具失败
from ..子智能体 import 标记相邻智能体发消息工具
from . import (
    列举智能体,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=['子智能体控制工具插件']

class 子智能体控制工具插件:
    '登记 `send_message` 工具'
    依赖=['tools','subagents']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        #投递确认和真正发送都闭包住当前上下文
        def 渲染投递(参数:dict,_值:object)->list:
            '渲染投递确认文本块。参数为 dict'
            return [{'type':'text','text':'消息已投递给智能体 '+参数['agent_id']}]
        def 执行投递(参数:dict,执行元数据:工具执行)->dict:
            '把 message 包成文本块并经相邻投递；返回已接受的 messageId'
            if 执行元数据.智能体 is None:
                raise 工具子智能体错误(
                    'send_message requires a calling agent (exec.agent was undefined)',
                    'NO_AGENT',
                )
            发送方=执行元数据.智能体
            内容=[{'type':'text','text':参数['message']}]
            选项={}
            try:
                消息标识=上下文.subagents.发送消息(
                    发送方,
                    会话标识(参数['agent_id']),
                    内容,
                    选项,
                )#收件箱已接受
            except 子智能体错误 as 错误:
                作为工具失败(错误)
            return {'messageId':消息标识}

        #登记后宿主把 send_message 认成相邻投递
        上下文.tools.登记(标记相邻智能体发消息工具(工具定义工具.定义工具({
            'name':'send_message',
            'description':(
                '向一个智能体发送消息。正在工作的智能体在下一步收到它；空闲的智能体用它开始新回合。'
                +'返回的是投递确认，不是该智能体的回答。'
            ),
            'parameters':{
                'agent_id':{
                    'type':'string',
                    'required':True,
                    'description':'你的直接可续跑子体的智能体 id，或者当你自己是常驻可续跑子体时，你的直接父体的 id。',
                },
                'message':{
                    'type':'string',
                    'required':True,
                    'description':'要投递给该智能体的消息。',
                },
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'messageId':{'type':'string','required':True},
                    },
                },
                'render':渲染投递,
            },
            'execute':执行投递,
        })))

default=子智能体控制工具插件
