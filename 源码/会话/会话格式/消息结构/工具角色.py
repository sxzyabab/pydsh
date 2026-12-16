'当前 v4 表示中的一等工具角色消息'
from ..异常 import 会话格式错误
from ..json import 是否会话格式json对象

__all__=['断言v4工具结果消息']

def 断言v4工具结果消息(事件):
    '校验一条 tool/result 行的原生 V4 一等工具角色消息'
    #不是 tool/result 就返回，否则取出消息上的身份字段
    if 事件['type']!='tool/result':
        return
    主语='format v4 '+事件['type']+' at seq '+str(事件['seq'])
    数据=事件.get('data')
    if not 是否会话格式json对象(数据):
        raise 会话格式错误(主语+' 的 data 必须是对象')
    消息=数据.get('message')
    if not 是否会话格式json对象(消息):
        raise 会话格式错误(主语+' 的 message 必须是对象')
    标识=消息.get('id')
    角色=消息.get('role')
    工具调用标识=消息.get('toolCallId')
    来源=消息.get('source')
    是否错误=消息.get('isError') if 'isError' in 消息 else None
    内容=消息.get('content')
    来源调用标识=来源.get('callId') if 是否会话格式json对象(来源) else None

    #id、工具角色、toolCallId 与来源必须一致
    if not isinstance(标识,str) or len(标识)==0:
        raise 会话格式错误(主语+' 需要一条带字符串 id 的一等消息')
    if 角色!='tool':
        raise 会话格式错误(主语+' 需要一条工具角色消息')
    if not isinstance(工具调用标识,str) or len(工具调用标识)==0 or 来源调用标识!=工具调用标识:
        raise 会话格式错误(主语+' 的 toolCallId 必须与其工具来源一致')
    if not 是否会话格式json对象(来源) or 来源.get('kind')!='tool':
        raise 会话格式错误(主语+' 需要工具来源')

    #内容不得含退役包装；错误元数据必须配上 isError
    if not isinstance(内容,list):
        raise 会话格式错误(主语+' 需要数组内容')
    for 块 in 内容:
        if 是否会话格式json对象(块) and 块.get('type')=='tool-result':
            raise 会话格式错误(主语+' 的内容不得包含已退役的 tool-result 包装')
    if 是否错误 is not None and not isinstance(是否错误,bool):
        raise 会话格式错误(主语+' 的 isError 若出现则必须是布尔')
    if 'error' in 数据 and 是否错误 is not True:
        raise 会话格式错误(主语+' 为非错误工具结果携带了错误元数据')
