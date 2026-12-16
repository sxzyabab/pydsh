'会话日志图像引用的内部查找'
from ....模型后端.llm import 助手流块列表

__all__=[]#内部步骤，不对外导出

def _内容块中的图(内容,谓词):
    '在内容块树中找匹配的图像引用'
    if not isinstance(内容,list):
        return None
    for 内容块 in 内容:
        if not isinstance(内容块,dict):
            continue
        if 内容块.get('type')=='image' and isinstance(内容块.get('attachment'),dict):
            引用=内容块['attachment']
            if 谓词(引用):
                return 引用
        if 内容块.get('type')=='tool-result':
            嵌套=_内容块中的图(内容块['content'] if 'content' in 内容块 else None,谓词)
            if 嵌套 is not None:
                return 嵌套
    return None

def _事件中的图(事件,谓词):
    '在会话事件载荷中找图像引用'
    数据=事件['data'] if 'data' in 事件 and isinstance(事件['data'],dict) else {}
    直接=_内容块中的图(数据['content'] if 'content' in 数据 else None,谓词)
    if 直接 is not None:
        return 直接
    消息=数据['message'] if 'message' in 数据 and isinstance(数据['message'],dict) else None
    if 消息 is not None:
        找到=_内容块中的图(消息['content'] if 'content' in 消息 else None,谓词)
        if 找到 is not None:
            return 找到
    for 插入 in (数据['inserted'] if 'inserted' in 数据 and isinstance(数据['inserted'],list) else []):
        if not isinstance(插入,dict):
            continue
        找到=_内容块中的图(插入['content'] if 'content' in 插入 else None,谓词)
        if 找到 is not None:
            return 找到
    if 事件['type'] in ('assistant/message','assistant/attempt'):
        流=数据['stream'] if 'stream' in 数据 else []
        #块结束事件有的包在 block 里，有的就是块本身
        for 内容块 in 助手流块列表(流,'block-end'):
            找到=_内容块中的图([内容块],谓词) if not isinstance(内容块,dict) or 'block' not in 内容块 else _内容块中的图([内容块['block']],谓词)
            if 找到 is not None:
                return 找到
    return None

def _引用图像(事件列表,附件标识):
    '按附件 id 在事件前缀中找图像引用'
    def 谓词(引用):
        '匹配 attachmentId'
        return str(引用['attachmentId'] if 'attachmentId' in 引用 else '')==str(附件标识)
    for 事件 in 事件列表:
        找到=_事件中的图(事件,谓词)
        if 找到 is not None:
            return 找到
    return None
