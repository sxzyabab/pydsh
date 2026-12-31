'子体助手输出的最终选取规则'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....模型后端.llm import 助手流工具
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=['助手输出累计','最终助手输出']

class 助手输出累计:
    '逐条记下助手输出；无会话事件时用推送文本'
    def __init__(自身):
        '初始无完整消息、无流式碎片'
        自身._消息=None#最后一条非空助手消息
        自身._碎片=[]#尚未拼成消息的流式文本

    def 推送(自身,事件:会话事件):
        '记下一条会话事件：非空助手消息成为候选最终答案，其内嵌流与任何仅日志的 attempt 扩展流式回退；其余事件不贡献'
        类型=事件.类型
        if 类型=='assistant/message':
            数据=事件.数据
            消息=数据['message'] if isinstance(数据,dict) and 'message' in 数据 else None
            内容=消息['content'] if isinstance(消息,dict) and 'content' in 消息 else None
            if 内容 is not None and len(内容)>0:
                自身._消息=内容
        if 类型=='assistant/message' or 类型=='assistant/attempt':
            数据=事件.数据
            流=数据['stream'] if isinstance(数据,dict) and 'stream' in 数据 else []
            自身.推送文本(助手流工具.拼接助手流文本(流 or []))

    def 推送文本(自身,文本:str|None):
        '用会话事件之外观察到的文本扩展流式回退。空段为空操作'
        if 文本 is not None and len(文本)>0:
            自身._碎片.append(文本)

    def 收集(自身)->list|None:
        '选取目前记下的最终输出。最后一条非空助手消息，否则累计流式文本，子体两者都没产出时为 None'
        if 自身._消息 is not None:
            return 自身._消息
        文本=''.join(自身._碎片)
        if len(文本)>0:
            return [{'type':'text','text':文本}]
        return None

def 最终助手输出(事件列表:list)->list|None:
    '对一份完整的子体自有事件后缀应用选取规则'
    累计=助手输出累计()
    for 事件 in 事件列表:
        累计.推送(事件)
    return 累计.收集()
