'会话日志图像引用的内部查找'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....模型后端.llm import 助手流工具
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=['图像引用工具']

class 图像引用工具:
    '会话日志与内容块树里图像引用的查找工具'

    @staticmethod
    def 内容块中的图(内容:object,谓词:可调用)->dict|None:
        '在内容块树中找匹配的图像引用'
        if not isinstance(内容,list):
            return None
        for 内容块 in 内容:
            if not isinstance(内容块,dict):
                continue
            if 'type' in 内容块 and 内容块['type']=='image' and 'attachment' in 内容块 and isinstance(内容块['attachment'],dict):
                引用=内容块['attachment']
                if 谓词(引用):
                    return 引用
            if 'type' in 内容块 and 内容块['type']=='tool-result':
                嵌套=图像引用工具.内容块中的图(内容块['content'] if 'content' in 内容块 else None,谓词)
                if 嵌套 is not None:
                    return 嵌套
        return None

    @staticmethod
    def 事件中的图(事件:会话事件,谓词:可调用)->dict|None:
        '在会话事件载荷中找图像引用'
        数据=事件.数据 if isinstance(事件.数据,dict) else {}
        直接=图像引用工具.内容块中的图(数据['content'] if 'content' in 数据 else None,谓词)
        if 直接 is not None:
            return 直接
        消息=数据['message'] if 'message' in 数据 and isinstance(数据['message'],dict) else None
        if 消息 is not None:
            找到=图像引用工具.内容块中的图(消息['content'] if 'content' in 消息 else None,谓词)
            if 找到 is not None:
                return 找到
        for 插入 in (数据['inserted'] if 'inserted' in 数据 and isinstance(数据['inserted'],list) else []):
            if not isinstance(插入,dict):
                continue
            找到=图像引用工具.内容块中的图(插入['content'] if 'content' in 插入 else None,谓词)
            if 找到 is not None:
                return 找到
        if 事件.类型 in ('assistant/message','assistant/attempt'):
            流=数据['stream'] if 'stream' in 数据 else []
            #块结束事件有的包在 block 里，有的就是块本身
            for 内容块 in 助手流工具.助手流块列表(流,'block-end'):
                找到=图像引用工具.内容块中的图([内容块],谓词) if not isinstance(内容块,dict) or 'block' not in 内容块 else 图像引用工具.内容块中的图([内容块['block']],谓词)
                if 找到 is not None:
                    return 找到
        return None

    @staticmethod
    def 引用图像(事件列表:list,附件标识:str)->dict|None:
        '按附件 id 在事件前缀中找图像引用'
        def 谓词(引用:dict)->bool:
            '匹配 attachmentId'
            return str(引用['attachmentId'] if 'attachmentId' in 引用 else '')==str(附件标识)
        for 事件 in 事件列表:
            找到=图像引用工具.事件中的图(事件,谓词)
            if 找到 is not None:
                return 找到
        return None
