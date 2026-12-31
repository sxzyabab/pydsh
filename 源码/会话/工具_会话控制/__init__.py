'向普通 Web 会话投递模型撰写的消息，发送方归属由运行时写入'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from dataclasses import dataclass as 数据类
lazy from ...内核.工具 import 工具执行,工具参数错误,线上键
lazy from .异常 import (
    会话消息错误,
    会话消息发给自己,
    会话已归档,
    会话由子智能体持有,
    工具上下文不可用错误,
)
lazy from ...模型后端.llm import 消息工具
lazy from . import 异常
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '会话消息错误','会话消息发给自己','会话已归档','会话由子智能体持有',
    '工具上下文不可用错误','工具_会话控制插件',
]


@数据类(frozen=True)
class 投递结果:
    'session_send_message 的结果'
    消息标识:str

    def 转字典(自身)->dict:
        '写成线协议值'
        return {'message_id':自身.消息标识}


class 工具_会话控制插件:
    '登记 session_send_message'
    依赖=['tools','sessionController','workspaceRegistry']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文

        def 断言未归档(会话标识:str):
            '已归档会话拒绝投递'
            if 会话标识 not in 上下文.workspaceRegistry.归档会话标识列:
                return
            raise 会话已归档(f'会话 "{会话标识}" 已归档；发送消息前请先取消归档')

        def 呈现调用(session_id:str,message:str)->dict:
            '待完成态卡片'
            return {
                'card':'generic',
                'kind':'other',
                'title':'发送消息',
                'rawInput':session_id,
                'content':[{'type':'text','text':message}],
            }

        @上下文.tools.登记(名称='session_send_message',呈现调用=呈现调用)
        def 发送消息(
            会话标识:Annotated[str,线上键('session_id'),'目标会话 ID。'],
            消息:Annotated[str,线上键('message'),'要送达的非空白消息。'],
            *,
            执行:工具执行,
        )->投递结果:
            '向一个独立会话发送消息。仅当用户明确要求你向另一个会话发送消息时才使用此工具。'
            #调用方、空白和发给自己先拒绝
            调用方=执行.智能体
            if 调用方 is None:
                raise 工具上下文不可用错误('session_send_message 需要调用方智能体')
            if len(消息.strip())==0:
                raise 工具参数错误(['message 必须含非空白文本'])
            if 会话标识==调用方.id:
                raise 会话消息发给自己('session_send_message 需要另一会话')
            断言未归档(会话标识)

            #解析目标；子会话正忙时改报本工具不可用
            找到=上下文.sessionController.解析智能体(会话标识)
            if type(找到) is dict and 'error' in 找到:
                错误=找到['error']
                #会话控制器把子智能体占用收成远程错误，码是线协议字段
                if type(错误).__name__!='远程错误' or 错误.code!='session/agent-busy':
                    raise 错误
                raise 会话由子智能体持有(
                    f'会话 "{会话标识}" 对 session_send_message 不可用',
                    错误,
                )
            断言未归档(会话标识)

            #拼转发消息并转向，交回 message_id
            智能体=找到['agent'] if type(找到) is dict and 'agent' in 找到 else 找到
            转发=消息工具.创建用户消息({
                'content':[
                    {'type':'text','text':f'会话 {调用方.id} 发来一条消息：'},
                    {'type':'text','text':消息},
                ],
                'source':{'kind':'agent-message','form':'relay','senderSessionId':调用方.id},
            })
            智能体.转向(转发)
            return 投递结果(转发['id'])

        return 发送消息


default=工具_会话控制插件
