'会话检索消费方用的第一方语义文本抽取'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=['事件文本抽取']


class 事件文本抽取:
    '把第一方会话事件收成可检索的语义文本。结构事件与未知类型不贡献文本'

    @staticmethod
    def 抽取(事件:会话事件)->str:
        '从一条第一方会话事件抽出可检索的语义文本'
        类型=事件.类型
        数据=事件.数据
        if 类型=='user/message':
            return 事件文本抽取.内容(数据['content'] if 'content' in 数据 else None)
        if 类型=='assistant/message':
            消息=数据['message'] if 'message' in 数据 else {}
            return 事件文本抽取.内容(消息['content'] if 'content' in 消息 else None)
        if 类型=='tool/call':
            return 事件文本抽取.拼接([
                数据['name'] if 'name' in 数据 else None,
                数据['arguments'] if 'arguments' in 数据 else None,
            ])
        if 类型=='tool/result':
            错误=数据['error'] if 'error' in 数据 else None
            消息=数据['message'] if 'message' in 数据 else {}
            return 事件文本抽取.拼接([
                事件文本抽取.内容(消息['content'] if 'content' in 消息 else None),
                错误['name'] if isinstance(错误,dict) and 'name' in 错误 else '',
                错误['code'] if isinstance(错误,dict) and 'code' in 错误 else '',
            ])
        if 类型=='todo/write':
            片段=[]
            待办列表=数据['todos'] if 'todos' in 数据 else []
            for 条 in 待办列表:
                片段.append(条['status'] if 'status' in 条 else None)
                片段.append(条['content'] if 'content' in 条 else None)
            return 事件文本抽取.拼接(片段)
        if 类型=='turn/end':
            return 事件文本抽取.回合结束(数据['reason'] if 'reason' in 数据 else None)
        return ''

    @staticmethod
    def 回合结束(原因:object)->str:
        '按回合结束原因抽出可检索文本'
        if not isinstance(原因,dict):
            return ''
        种类=原因['kind'] if 'kind' in 原因 else None
        if 种类=='error':
            错误=原因['error'] if 'error' in 原因 else {}
            消息=错误['message'] if isinstance(错误,dict) and 'message' in 错误 else ''
            return 事件文本抽取.拼接(['error',消息])
        if 种类=='aborted':
            return 'aborted'
        if 种类 in ('max-tokens','interrupted'):
            return 种类
        return ''#完成与未知不贡献

    @staticmethod
    def 内容(内容:object)->str:
        '把内容块列表收成换行拼接的语义文本'
        片段=[]
        块列表=内容 if isinstance(内容,list) else []
        for 内容块 in 块列表:
            片段.extend(事件文本抽取.块(内容块))
        return 事件文本抽取.拼接(片段)

    @staticmethod
    def 块(内容块:object)->list:
        '从单块抽出可检索片段'
        if not isinstance(内容块,dict):
            return []
        类型=内容块['type'] if 'type' in 内容块 else None
        if 类型=='text':
            return [内容块['text'] if 'text' in 内容块 else '']
        if 类型=='tool-call':
            return [
                内容块['name'] if 'name' in 内容块 else '',
                内容块['arguments'] if 'arguments' in 内容块 else '',
            ]
        return []#推理与未知块不贡献

    @staticmethod
    def 拼接(片段列表:list)->str:
        '去空白、丢掉空串、换行拼接'
        干净=[str(段).strip() for 段 in 片段列表 if 段 is not None and str(段).strip()!='']
        return '\n'.join(干净)
