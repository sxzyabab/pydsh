'原生来源准入与已声明消息槽遍历'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..异常 import 会话格式错误
lazy from ..json import 会话格式json工具

__all__=['消息来源校验']

class 消息来源校验:
    '耐久消息槽位上的生产者归属'

    @staticmethod
    def 断言来源(消息:dict):
        '要求消息来源为生产者自有种类'
        来源值=消息.get('source')
        if (not 会话格式json工具.是否会话格式json对象(来源值) or not isinstance(来源值.get('kind'),str)
            or len(来源值['kind'])==0 or 来源值['kind']=='plugin'):
            raise 会话格式错误('format v4 消息需要生产者自有的来源种类')

    @staticmethod
    def 映射事件消息(事件:dict,变换:可调用)->dict:
        '只走访第一方事件载荷携带的消息；返回事件或改写后的副本'
        数据=事件['data']
        if not 会话格式json工具.是否会话格式json对象(数据):
            return 事件
        if 事件['type']=='user/message':
            消息=变换(数据)
            return 事件 if 消息 is 数据 else {**事件,'data':消息}
        if 事件['type'] in ('developer/message','system/message','assistant/message','tool/result'):
            if not 会话格式json工具.是否会话格式json对象(数据.get('message')):
                raise 会话格式错误(事件['type']+' 需要一条消息')
            消息=变换(数据['message'])
            return 事件 if 消息 is 数据['message'] else {**事件,'data':{**数据,'message':消息}}
        字段名='inserted' if 事件['type']=='agent/inbox/spliced' else ('messages' if 事件['type']=='session/title-llm-request' else None)
        if 字段名 is None:
            return 事件
        消息列表=数据.get(字段名)
        if not isinstance(消息列表,list):
            raise 会话格式错误(事件['type']+' 需要消息数组')
        改写结果=[]
        for 项 in 消息列表:
            if not 会话格式json工具.是否会话格式json对象(项):
                raise 会话格式错误(事件['type']+' 需要消息对象')
            改写结果.append(变换(项))
        if all(改写 is 原文 for 改写,原文 in zip(改写结果,消息列表)):
            return 事件
        return {**事件,'data':{**数据,字段名:改写结果}}

    @staticmethod
    def 断言(事件:dict):
        '校验每个已声明耐久消息槽位上的生产者归属'

        def 变换(消息:dict)->dict:
            '校验一条消息的来源'
            消息来源校验.断言来源(消息)
            return 消息
        消息来源校验.映射事件消息(事件,变换)

    @staticmethod
    def 断言源行准入(行:object):
        '即使行可恢复失败，也拒绝已退役来源语法'
        if not 会话格式json工具.是否会话格式json对象(行) or not 会话格式json工具.是否会话格式json对象(行.get('data')):#不完整则交给解码
            return
        数据=行['data']
        if 行.get('type')=='user/message':
            消息列表=[数据]
        elif 行.get('type') in ('system/message','assistant/message','tool/result'):
            消息列表=[数据.get('message')]
        elif 行.get('type')=='agent/inbox/spliced':
            消息列表=数据.get('inserted')
        elif 行.get('type')=='session/title-llm-request':
            消息列表=数据.get('messages')
        else:
            消息列表=[]
        if not isinstance(消息列表,list):#非数组则交给解码
            return
        for 消息 in 消息列表:
            if not 会话格式json工具.是否会话格式json对象(消息):#不完整跳过
                continue
            来源值=消息.get('source')
            if 会话格式json工具.是否会话格式json对象(来源值) and 来源值.get('kind')=='plugin':
                消息来源校验.断言来源(消息)

