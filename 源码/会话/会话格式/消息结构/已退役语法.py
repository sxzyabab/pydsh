'已退役原生语法即使在可恢复的物理行失败之后仍硬性拒绝'
from __future__ import annotations
lazy from ..异常 import 会话格式错误,会话格式不支持迁移错误
lazy from ..json import 会话格式json工具

__all__=['已退役语法校验']

class 已退役语法校验:
    '已发布 tool-result 包装、退役事件类型与退役头字段'

    @staticmethod
    def 断言块(内容块:object,主语:str):
        '拒绝已发布 tool-result 包装'
        if 会话格式json工具.是否会话格式json对象(内容块) and 内容块.get('type')=='tool-result':
            raise 会话格式错误(主语+' 不得包含已退役的 tool-result 包装')

    @staticmethod
    def 断言内容(内容:object,主语:str):
        '断言内容数组中每一块'
        if isinstance(内容,list):
            for 块 in 内容:
                已退役语法校验.断言块(块,主语)

    @staticmethod
    def 断言消息内容(消息:object,主语:str):
        '断言消息对象上的内容'
        if 会话格式json工具.是否会话格式json对象(消息):
            已退役语法校验.断言内容(消息.get('content'),主语)

    @staticmethod
    def 断言流分块(条目:object,主语:str):
        '断言助手流里一块分块'
        if not 会话格式json工具.是否会话格式json对象(条目) or 条目.get('type')!='chunk':
            return
        分块=条目.get('chunk')
        if not 会话格式json工具.是否会话格式json对象(分块):
            return
        if 分块.get('type')=='block-end':
            已退役语法校验.断言块(分块.get('block'),主语)
        if 分块.get('type')=='block-start' and 分块.get('blockType')=='tool-result':
            raise 会话格式错误(主语+' 不得包含已退役的 tool-result 包装')

    @staticmethod
    def 断言(行:object):
        '拒绝已退役头、PTC 标签，以及解释槽里的 tool-result 块'
        #不是对象就返回；仍必需的前代 PTC 事件拒绝迁移
        if not 会话格式json工具.是否会话格式json对象(行):
            return
        if (行.get('type')=='tool/code-dispatch-start' or 行.get('type')=='tool/code-dispatch') and 行.get('ignorable') is not True:
            raise 会话格式不支持迁移错误(f'format v4 拒绝已退役事件类型 {行.get("type")}')

        #request/header 在返回前拒绝退役的 header.system
        数据=行.get('data')
        if 行.get('type')=='request/header':
            if not 会话格式json工具.是否会话格式json对象(数据) or not 会话格式json工具.是否会话格式json对象(数据.get('header')):
                raise 会话格式错误('format v4 的 request/header 需要 data 和 header 对象')
            if 'system' in 数据['header']:
                raise 会话格式错误('format v4 的 request/header 拒绝已退役的 header.system')
            return

        #没有对象载荷就返回；其余类型检查内容里的 tool-result
        if not 会话格式json工具.是否会话格式json对象(数据):
            return
        主语=f'format v4 {行.get("type")} at seq {行.get("seq")} content'
        类型=行.get('type')
        if 类型=='user/message':
            已退役语法校验.断言内容(数据.get('content'),主语)
        elif 类型 in ('developer/message','assistant/message','team/message/queued'):
            已退役语法校验.断言消息内容(数据.get('message'),主语)
        elif 类型=='agent/inbox/spliced' or 类型=='session/title-llm-request':
            消息列表=数据.get('inserted' if 类型=='agent/inbox/spliced' else 'messages')
            if isinstance(消息列表,list):
                for 消息 in 消息列表:
                    已退役语法校验.断言消息内容(消息,主语)
        elif 类型=='compaction/summary':
            已退役语法校验.断言内容(数据.get('summary'),主语)
            已退役语法校验.断言内容(数据.get('rawOutput'),主语)
        elif 类型=='tool/ptc-dispatch':
            已退役语法校验.断言内容(数据.get('content'),主语)

        #助手流里的 block 同样拒绝该包装
        if (类型=='assistant/message' or 类型=='assistant/attempt') and isinstance(数据.get('stream'),list):
            for 条目 in 数据['stream']:
                已退役语法校验.断言流分块(条目,主语)

