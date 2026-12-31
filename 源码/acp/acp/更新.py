'由已提交 DSH 会话事件派生的标准 ACP 更新'
from __future__ import annotations
lazy import json
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from .内容 import ACP内容工具,出站文本,出站图像
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

__all__=['助手更新列表','工具调用更新','工具结果更新','ACP更新工具']

@数据类
class 桥接文本更新:
    '自动化桥发出的助手文本，没有消息号'
    文本:str

@数据类
class 助手思考更新:
    '已提交思考文本'
    消息标识:object
    文本:str

@数据类
class 助手消息更新:
    '已提交助手块'
    消息标识:object
    内容:object

@数据类
class 工具调用更新体:
    '一次工具调用开始'
    调用标识:object
    标题:object
    原始输入:object

@数据类
class 工具结果更新体:
    '一次工具调用结束'
    调用标识:object
    失败:bool
    内容:list

@数据类
class 用量更新体:
    '当前上下文占用'
    令牌数:object
    容量:object

class ACP更新工具:
    '把 ACP 更新对象写成 session/update 的参数体'

    @staticmethod
    def 编码更新体(更新:object)->dict:
        '只在这里把更新写成 session/update 的参数体'
        def 编码出站内容(内容:object)->dict:
            '出站文本或图像写成线路块'
            if isinstance(内容,出站文本):
                return {'type':'text','text':内容.文本}
            if isinstance(内容,出站图像):
                return {'type':'image','data':内容.数据,'mimeType':内容.媒体类型}
            raise TypeError(type(内容).__name__)

        #按更新类填写 sessionUpdate；不认识的类型直接失败
        if isinstance(更新,桥接文本更新):
            return {
                'sessionUpdate':'agent_message_chunk',
                'content':{'type':'text','text':更新.文本},
            }
        if isinstance(更新,助手思考更新):
            return {
                'sessionUpdate':'agent_thought_chunk',
                'messageId':更新.消息标识,
                'content':{'type':'text','text':更新.文本},
            }
        if isinstance(更新,助手消息更新):
            return {
                'sessionUpdate':'agent_message_chunk',
                'messageId':更新.消息标识,
                'content':编码出站内容(更新.内容),
            }
        if isinstance(更新,工具调用更新体):
            return {
                'sessionUpdate':'tool_call',
                'toolCallId':更新.调用标识,
                'title':更新.标题,
                'kind':'other',
                'status':'in_progress',
                'rawInput':更新.原始输入,
            }
        if isinstance(更新,工具结果更新体):
            return {
                'sessionUpdate':'tool_call_update',
                'toolCallId':更新.调用标识,
                'status':'failed' if 更新.失败 else 'completed',
                'content':[{'type':'content','content':编码出站内容(块)} for 块 in 更新.内容],
            }
        if isinstance(更新,用量更新体):
            return {
                'sessionUpdate':'usage_update',
                'used':更新.令牌数,
                'size':更新.容量,
            }
        raise TypeError(type(更新).__name__)


def 助手更新列表(上下文:上下文,会话:会话,事件:会话事件)->list:
    '按块序转换一条已提交助手消息及其上下文用量'
    数据=事件.数据
    消息=数据['message']
    原始内容=消息['content'] if 'content' in 消息 else []
    更新=[]
    for 块 in 原始内容:
        种类=块['type'] if isinstance(块,dict) and 'type' in 块 else None
        if 种类=='reasoning':
            文本=块['text'] if isinstance(块,dict) and 'text' in 块 else ''
            if isinstance(文本,str) and len(文本)>0:
                更新.append(ACP更新工具.编码更新体(助手思考更新(消息['id'],文本)))
            continue
        转换=ACP内容工具.助手块转ACP(上下文,块)
        if 转换 is not None:
            更新.append(ACP更新工具.编码更新体(助手消息更新(消息['id'],转换)))
    用量=数据['usage'] if 'usage' in 数据 else None
    if 用量 is None:
        return 更新
    上下文信息=会话.请求上下文()
    if 上下文信息 is None or 'contextWindow' not in 上下文信息:
        return 更新
    容量=上下文信息['contextWindow']
    计量=上下文.获取服务('tokenMeter')
    if 容量 is None or 计量 is None:
        return 更新
    令牌数=计量.测量(会话).合计令牌
    更新.append(ACP更新工具.编码更新体(用量更新体(令牌数,容量)))
    return 更新

def 工具调用更新(事件:会话事件)->dict:
    '从耐久调用事实开始一次通用 ACP 工具生命周期'
    数据=事件.数据
    原始参数=数据['arguments']
    try:
        原始输入=json.loads(原始参数)
    except Exception:
        原始输入=原始参数
    return ACP更新工具.编码更新体(工具调用更新体(数据['callId'],数据['name'],原始输入))

def 工具结果更新(上下文:上下文,事件:会话事件)->dict:
    '用已提交的面向模型结果结束一次通用 ACP 工具生命周期'
    消息=事件.数据['message']
    原始内容=消息['content'] if 'content' in 消息 and 消息['content'] else []
    内容=[]
    for 块 in 原始内容:
        转换=ACP内容工具.助手块转ACP(上下文,块)
        if 转换 is not None:
            内容.append(转换)
    失败='isError' in 消息 and 消息['isError'] is True
    return ACP更新工具.编码更新体(工具结果更新体(消息['toolCallId'],失败,内容))
