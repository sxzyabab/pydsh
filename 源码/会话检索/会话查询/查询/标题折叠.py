'从事件日志折叠最新标题'

__all__=['折叠会话标题']

def 折叠会话标题(事件列表):
    '折叠最新已记录标题，不查可变元数据；无标题事件时返回 None'
    事件=None
    for 项 in 事件列表:
        if 项['type']=='session/title':
            事件=项
    if 事件 is None:
        return None
    数据=事件['data']
    return {
        'title':数据['title'],
        'messageSeqs':数据['messageSeqs'] if 'messageSeqs' in 数据 else None,
        'source':数据['source'],
        'eventSeq':事件['seq'],
        'updatedAt':事件['time'],
    }
