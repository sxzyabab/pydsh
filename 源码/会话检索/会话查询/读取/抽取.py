'会话检索消费方用的第一方语义文本抽取'

__all__=['抽取会话事件文本','回合结束文本','内容文本','块文本','拼接文本']

def 抽取会话事件文本(事件):
    '从一条第一方会话事件抽出可检索的语义文本'
    类型=事件['type']
    数据=事件['data'] if 'data' in 事件 else {}
    if 类型=='user/message':
        return 内容文本(数据['content'] if 'content' in 数据 else None)
    if 类型=='assistant/message':
        消息=数据['message'] if 'message' in 数据 else {}
        return 内容文本(消息['content'] if 'content' in 消息 else None)
    if 类型=='tool/call':
        return 拼接文本([数据['name'] if 'name' in 数据 else None,数据['arguments'] if 'arguments' in 数据 else None])
    if 类型=='tool/result':
        错误=数据['error'] if 'error' in 数据 else None
        消息=数据['message'] if 'message' in 数据 else {}
        return 拼接文本([
            内容文本(消息['content'] if 'content' in 消息 else None),
            错误['name'] if isinstance(错误,dict) and 'name' in 错误 else '',
            错误['code'] if isinstance(错误,dict) and 'code' in 错误 else '',
        ])
    if 类型=='todo/write':
        片段=[]
        待办列表=数据['todos'] if 'todos' in 数据 else []
        for 条 in 待办列表:
            片段.append(条['status'] if 'status' in 条 else None)
            片段.append(条['content'] if 'content' in 条 else None)
        return 拼接文本(片段)
    if 类型=='turn/end':
        return 回合结束文本(数据['reason'] if 'reason' in 数据 else None)
    return ''#结构边界与未知类型不贡献文本

def 回合结束文本(原因):
    '按回合结束原因抽出可检索文本'
    if not isinstance(原因,dict):
        return ''
    种类=原因['kind'] if 'kind' in 原因 else None
    if 种类=='error':
        错误=原因['error'] if 'error' in 原因 else {}
        消息=错误['message'] if isinstance(错误,dict) and 'message' in 错误 else ''
        return 拼接文本(['error',消息])
    if 种类=='aborted':
        return 'aborted'
    if 种类 in ('max-tokens','interrupted'):
        return 种类
    return ''#完成与未知不贡献

def 内容文本(内容):
    '把内容块列表收成换行拼接的语义文本'
    片段=[]
    块列表=内容 if isinstance(内容,list) else []
    for 内容块 in 内容块列表:
        片段.extend(块文本(内容块))
    return 拼接文本(片段)

def 块文本(内容块):
    '从单块抽出可检索片段'
    if not isinstance(内容块,dict):
        return []
    类型=内容块['type'] if 'type' in 内容块 else None
    if 类型=='text':
        return [内容块['text'] if 'text' in 内容块 else '']
    if 类型=='tool-call':
        return [内容块['name'] if 'name' in 内容块 else '',内容块['arguments'] if 'arguments' in 内容块 else '']
    return []#推理与未知块不贡献

def 拼接文本(片段列表):
    '去空白、丢掉空串、换行拼接'
    干净=[str(段).strip() for 段 in 片段列表 if 段 is not None and str(段).strip()!='']
    return '\n'.join(干净)
