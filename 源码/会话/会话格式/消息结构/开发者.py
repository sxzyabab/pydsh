'原生 v4 开发者消息与推迟工具模式校验'
from __future__ import annotations
lazy from ..异常 import 会话格式错误
lazy from ..json import 会话格式json工具

__all__=['开发者消息校验']

class 开发者消息校验:
    'developer/message 载荷与其余事件载荷里的工具变更块'

    @staticmethod
    def 断言工具变更(块:object,开发者:bool):
        '校验 tool-addition / tool-removal 块'
        if not 会话格式json工具.是否会话格式json对象(块) or 块.get('type') not in ('tool-addition','tool-removal'):
            return
        if not 开发者:
            raise 会话格式错误(f'format v4 的 {块.get("type")} 需要开发者角色')
        会话格式json工具.要求字符串(块.get('toolName'),f'format v4 的 {块.get("type")} 的 toolName',True)
        if 块.get('type')=='tool-addition' and 'tool' in 块:
            raise 会话格式错误('format v4 的 tool-addition 不得内联工具定义')

    @staticmethod
    def 断言内容(待验值:object,开发者:bool=False):
        '走访内容数组上的工具变更块'
        if isinstance(待验值,list):
            for 内容块 in 待验值:
                开发者消息校验.断言工具变更(内容块,开发者)

    @staticmethod
    def 断言开发者消息(消息:dict):
        '校验开发者消息身份、内容与生产者来源'
        开发者消息校验.断言内容(消息.get('content'),True)
        来源=消息.get('source')
        if (not isinstance(消息.get('id'),str) or len(消息['id'])==0
            or not isinstance(消息.get('content'),list) or not 会话格式json工具.是否会话格式json对象(来源)
            or not isinstance(来源.get('kind'),str) or len(来源['kind'])==0 or 来源['kind']=='plugin'):
            raise 会话格式错误('format v4 开发者消息需要 id、角色、content，以及生产者自有的来源')

    @staticmethod
    def 断言普通消息(待验值:object):
        '普通消息损坏交给解码器；此处拒绝已识别的仅 V4 值'
        if not 会话格式json工具.是否会话格式json对象(待验值):
            return
        if 待验值.get('role')=='developer':
            raise 会话格式错误('format v4 的 developer/message 与 developer 角色必须同时出现')
        开发者消息校验.断言内容(待验值.get('content'))

    @staticmethod
    def 断言流分块(条目:object):
        '校验助手流里一块工具变更分块'
        if not 会话格式json工具.是否会话格式json对象(条目) or 条目.get('type')!='chunk':
            return
        分块=条目.get('chunk')
        if not 会话格式json工具.是否会话格式json对象(分块):
            return
        if 分块.get('type')=='block-end':
            开发者消息校验.断言工具变更(分块.get('block'),False)
        if 分块.get('type')=='block-start' and 分块.get('blockType') in ('tool-addition','tool-removal'):
            raise 会话格式错误('format v4 的工具变更块需要开发者角色')

    @staticmethod
    def 断言(事件:dict):
        '校验原生 V4 开发者消息、工具变更块与推迟工具模式'
        #data 不是对象时，只有 developer/message 失败
        数据=事件.get('data')
        if not 会话格式json工具.是否会话格式json对象(数据):
            if 事件.get('type')=='developer/message':
                raise 会话格式错误('format v4 的 developer/message 的 data 必须是对象')
            return

        #开发者事件核对角色和正的回合步骤；有工具追加才允许 headerSeq
        if 事件.get('type')=='developer/message':
            消息=数据.get('message')
            if not 会话格式json工具.是否会话格式json对象(消息) or 消息.get('role')!='developer':
                raise 会话格式错误('format v4 的 developer/message 需要 turn、step 和一条开发者消息')
            for 字段 in ('turn','step'):
                if 会话格式json工具.会话格式计数(数据.get(字段),'developer/message '+字段)==0:#须为正
                    raise 会话格式错误('developer/message 的 '+字段+' 必须为正')
            开发者消息校验.断言开发者消息(消息)
            内容=消息['content']
            有追加=any(会话格式json工具.是否会话格式json对象(块) and 块.get('type')=='tool-addition' for 块 in 内容)
            if 有追加:
                会话格式json工具.会话格式计数(数据.get('headerSeq'),'developer/message headerSeq')
            elif 'headerSeq' in 数据:
                raise 会话格式错误('format v4 的 developer/message 在没有工具追加时必须省略 headerSeq')
        else:
            类型=事件.get('type')
            if 类型=='user/message':
                开发者消息校验.断言普通消息(数据)
            elif 类型 in ('system/message','assistant/message','tool/result'):
                开发者消息校验.断言普通消息(数据.get('message'))
            elif 类型=='agent/inbox/spliced' or 类型=='session/title-llm-request':
                消息列表=数据.get('inserted' if 类型=='agent/inbox/spliced' else 'messages')
                if isinstance(消息列表,list):
                    for 消息 in 消息列表:
                        开发者消息校验.断言普通消息(消息)

        #压缩摘要、助手流里的工具变更，以及请求头的推迟加载分开查
        if 事件.get('type')=='compaction/summary':
            开发者消息校验.断言内容(数据.get('summary'))
            开发者消息校验.断言内容(数据.get('rawOutput'))
        if (事件.get('type')=='assistant/message' or 事件.get('type')=='assistant/attempt') and isinstance(数据.get('stream'),list):
            for 条目 in 数据['stream']:
                开发者消息校验.断言流分块(条目)
        if 事件.get('type')=='request/header' and 会话格式json工具.是否会话格式json对象(数据.get('header')):
            工具列表=数据['header'].get('tools')
            if isinstance(工具列表,list):
                for 工具 in 工具列表:
                    if not 会话格式json工具.是否会话格式json对象(工具) or 'deferLoading' not in 工具:
                        continue
                    if 工具.get('deferLoading') is not True:
                        raise 会话格式错误('format v4 工具的 deferLoading 若出现则必须为 true')

