'当前 v4 表示中的一等工具角色消息'
from __future__ import annotations
lazy from ..异常 import 会话格式错误
lazy from ..json import 会话格式json工具

__all__=['工具角色校验']

class 工具角色校验:
    'tool/result 行上的一等工具角色消息'

    @staticmethod
    def 断言(事件:dict):
        '校验一条 tool/result 行的原生 V4 一等工具角色消息'
        #不是 tool/result 就返回，否则取出消息上的身份字段
        if 事件['type']!='tool/result':
            return
        主语=f'format v4 {事件["type"]} at seq {事件["seq"]}'
        数据=会话格式json工具.要求对象(事件.get('data'),主语+' 的 data')
        消息=会话格式json工具.要求对象(数据.get('message'),主语+' 的 message')
        标识=消息.get('id')
        角色=消息.get('role')
        工具调用标识=消息.get('toolCallId')
        来源=消息.get('source')
        是否错误=消息.get('isError') if 'isError' in 消息 else None
        内容=消息.get('content')
        来源调用标识=来源.get('callId') if 会话格式json工具.是否会话格式json对象(来源) else None

        #id、工具角色、toolCallId 与来源必须一致
        会话格式json工具.要求字符串(标识,主语+' 需要一条带字符串 id 的一等消息',True)
        if 角色!='tool':
            raise 会话格式错误(主语+' 需要一条工具角色消息')
        if not isinstance(工具调用标识,str) or len(工具调用标识)==0 or 来源调用标识!=工具调用标识:
            raise 会话格式错误(主语+' 的 toolCallId 必须与其工具来源一致')
        if not 会话格式json工具.是否会话格式json对象(来源) or 来源.get('kind')!='tool':
            raise 会话格式错误(主语+' 需要工具来源')

        #内容不得含退役包装；错误元数据必须配上 isError
        if not isinstance(内容,list):
            raise 会话格式错误(主语+' 需要数组内容')
        for 块 in 内容:
            if 会话格式json工具.是否会话格式json对象(块) and 块.get('type')=='tool-result':
                raise 会话格式错误(主语+' 的内容不得包含已退役的 tool-result 包装')
        if 是否错误 is not None and not isinstance(是否错误,bool):
            raise 会话格式错误(主语+' 的 isError 若出现则必须是布尔')
        if 'error' in 数据 and 是否错误 is not True:
            raise 会话格式错误(主语+' 为非错误工具结果携带了错误元数据')

