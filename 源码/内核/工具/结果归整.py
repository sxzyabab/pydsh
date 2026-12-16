'工具结果的归整：无损快照、失败消息与失败结果'
from ...模型后端.llm import harness错误 as 框架错误
from ...工具.值 import 快照json值
from .异常 import 工具输出错误
from .执行 import 工具结果

__all__=[
    '错误消息','从内容取失败消息','物化呈现','错误详情',
    '投影失败','快照投影','快照工具值','工具错误结果','结果换内容',
]

def 错误消息(错误):
    '从任意抛出值取一段人类可读消息。Python 异常没有 message 属性，dict 那条是跨线的错误对象'
    if isinstance(错误,dict) and isinstance(错误.get('message'),str):
        return 错误['message']
    return str(错误)

def 从内容取失败消息(内容):
    '从策略反馈导出一条失败消息，不改其已渲染块'
    文本列表=[]
    for 内容块 in 内容:
        if 内容块['type']=='text':
            文本列表.append(内容块['text'] if 'text' in 内容块 else '')
        else:
            文本列表.append('['+str(内容块['type'])+' content]')
    文本='\n'.join(文本列表)
    return 文本 if len(文本)>0 else '工具结果被执行后策略拦截'

def 物化呈现(结果):
    '''把结果对象快照成耐久呈现。

    值单独并入：它已由 快照工具值 快照过，再走一次 JSON 往返只会白费一遍
    '''
    呈现={'content':结果.内容,'isError':结果.是否错误}
    if 结果.错误 is not None:
        呈现['error']=结果.错误
    if 结果.元数据 is not None:
        呈现['meta']=结果.元数据
    if len(结果.附加上下文)>0:
        呈现['additionalContexts']=结果.附加上下文
    if 结果.是否错误:
        return 快照json值(呈现)
    if 结果.结束本轮:
        呈现['concludesTurn']=True
    脱离=快照json值(呈现)
    脱离['value']=结果.函数体值
    return 脱离

def 错误详情(错误):
    '抛出的框架错误的结构化 name/code，否则 None'
    if isinstance(错误,框架错误):
        return {'name':错误.name,'code':错误.code}
    return None

def 投影失败(工具名,投影器,错误):
    '把一次投影器异常转成规范的非法输出失败'
    return 工具输出错误(工具名,['output.'+投影器+' 失败: '+错误消息(错误)])

def 快照投影(工具名,投影器,候选):
    '在后续耐久结果物化之前快照一次投影器结果'
    try:
        return 快照json值(候选)
    except ValueError:
        raise 工具输出错误(工具名,['output.'+投影器+' 返回了非无损 JSON'])

def 快照工具值(工具名,候选):
    '把一次函数体或策略值快照进规范非法输出失败类'
    try:
        return 快照json值(候选)
    except ValueError:
        raise 工具输出错误(工具名,['value 不是无损 JSON'])

def 工具错误结果(错误):
    '任意抛出值转成失败结果对象'
    信息=错误详情(错误)
    消息=错误消息(错误)
    失败={'message':消息}
    if 信息 is not None:
        失败['info']=信息
    return 工具结果(内容=[{'type':'text','text':'错误: '+消息}],是否错误=True,错误=失败)

def 结果换内容(结果,内容):
    '只换内容块，其余字段原样'
    return 结果.换成(内容=list(内容))
