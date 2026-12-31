'翻译 Messages 事件，保住块顺序与累计用量'
from __future__ import annotations
lazy import json
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ...llm import 语言模型错误
lazy from ...llm import 标识构造工具
lazy from ..模型与定价.回放 import 回放工具

__all__=['消息流翻译器']

用量键=frozendict({
    'input_tokens':'inputTokens',
    'output_tokens':'outputTokens',
    'cache_read_input_tokens':'cacheReadTokens',
    'cache_creation_input_tokens':'cacheWriteTokens',
})

class 流内容块:
    '一条正在组装的响应块。内容与回放都是 Harness 流协议块'
    def __init__(自身,序号:int,内容:dict,回放:dict):
        '记下序号、起始内容与原生回放条目'
        自身.序号=序号
        自身.内容=内容
        自身.回放=回放
        自身.参数缓冲=''
        自身.已封=False

    def 追加文本(自身,文本:str):
        '把增量拼进当前文本'
        自身.内容['text']+=文本

    def 追加签名(自身,签名:str):
        '原生思考签名按到达顺序拼起来'
        自身.回放['signature']=(自身.回放['signature'] if 'signature' in 自身.回放 else '')+签名

    def 追加参数(自身,参数增量:str):
        '工具参数是逐段 JSON 文本，封块时才写回内容'
        自身.参数缓冲+=参数增量

    def 封块(自身):
        '封块时把参数缓冲写回工具调用内容'
        自身.已封=True
        if 自身.内容['type']=='tool-call' and len(自身.参数缓冲)>0:
            自身.内容['arguments']=自身.参数缓冲

class 用量累加:
    '一次流的累计令牌用量。交出时按 Harness 用量块原键'
    def __init__(自身):
        '从零开始'
        自身.计数={'inputTokens':0,'outputTokens':0}

    def 累加(自身,原始:object):
        '累加用量字段；非法值当场畸形'
        字段=回放工具.对象(原始)
        for 线路,本地 in 用量键.items():
            字段值=字段[线路] if 线路 in 字段 else None
            if 字段值 is None:
                continue
            if (not isinstance(字段值,int)) or isinstance(字段值,bool) or 字段值<0:
                消息流翻译器.畸形('非法的 '+线路)
            自身.计数[本地]=字段值

    def 结算(自身)->dict:
        '补上总量后交出用量块'
        总量=(自身.计数['inputTokens']+自身.计数['outputTokens']
            +(自身.计数['cacheReadTokens'] if 'cacheReadTokens' in 自身.计数 else 0)
            +(自身.计数['cacheWriteTokens'] if 'cacheWriteTokens' in 自身.计数 else 0))
        自身.计数['totalTokens']=总量
        return 自身.计数

class 消息流翻译器:
    '把已分帧解码的 SSE 事件流译成 Harness 流协议块'
    def __init__(自身,模型:str):
        '记下模型与本次流的组装状态'
        自身.模型=模型
        自身.块表={}
        自身.用量=用量累加()
        自身.已开始=False
        自身.原因=None

    @staticmethod
    def 畸形(细节:str):
        '流畸形'
        raise 语言模型错误('DeepSeek 消息流：'+细节,'MALFORMED_RESPONSE')

    @staticmethod
    def 字符串(原文:object)->str:
        '从提供方 JSON 解码必填字符串'
        if not isinstance(原文,str):
            raise 语言模型错误('DeepSeek 消息期望一个字符串字段','MALFORMED_RESPONSE')
        return 原文

    @staticmethod
    def 取下标(事件:dict)->int:
        '块下标'
        下标=事件['index'] if 'index' in 事件 else None
        if (not isinstance(下标,int)) or isinstance(下标,bool) or 下标<0:
            消息流翻译器.畸形('块下标非法')
        return 下标

    @staticmethod
    def 停止原因(原始:object)->dict:
        'finish reason 映射'
        if 原始=='end_turn' or 原始=='stop_sequence':
            return {'kind':'stop'}
        if 原始=='tool_use':
            return {'kind':'tool-calls'}
        if 原始=='max_tokens':
            return {'kind':'max-tokens'}
        消息流翻译器.畸形('不支持的停止原因 '+str(原始))

    def 开块(自身,事件:dict,线路下标:int)->流内容块:
        'content_block_start'
        原生=回放工具.对象(事件['content_block'] if 'content_block' in 事件 else None)
        种类=原生['type'] if 'type' in 原生 else None
        if 种类=='text':
            内容={'type':'text','text':自身.字符串(原生['text'] if 'text' in 原生 else None)}
            回放={'type':'text'}
        elif 种类=='thinking':
            内容={'type':'reasoning','text':自身.字符串(原生['thinking'] if 'thinking' in 原生 else None)}
            回放={'type':'reasoning'}
            签名=原生['signature'] if 'signature' in 原生 else None
            if 签名 is not None:
                回放['signature']=自身.字符串(签名)
        elif 种类=='tool_use':
            内容={
                'type':'tool-call',
                'id':标识构造工具.调用标识(自身.字符串(原生['id'] if 'id' in 原生 else None)),
                'name':自身.字符串(原生['name'] if 'name' in 原生 else None),
                'arguments':紧凑json编码(回放工具.对象(原生['input'] if 'input' in 原生 else None)),
            }
            if not 内容['id'] or not 内容['name']:
                自身.畸形('工具身份为空')
            回放={'type':'tool-call'}
        else:
            raise 语言模型错误('DeepSeek 消息不支持响应块 '+str(种类),'UNSUPPORTED_CONTENT')
        内容块=流内容块(len(自身.块表),内容,回放)
        自身.块表[线路下标]=内容块
        return 内容块

    @staticmethod
    def 增量(内容块:流内容块,原始:object)->dict|None:
        'content_block_delta 译成一条增量块；签名增量本身不发块'
        增量=回放工具.对象(原始)
        内容=内容块.内容
        种类=增量['type'] if 'type' in 增量 else None
        if 种类=='text_delta' and 内容['type']=='text':
            文本=消息流翻译器.字符串(增量['text'] if 'text' in 增量 else None)
            内容块.追加文本(文本)
            return {'type':'text-delta','index':内容块.序号,'text':文本}
        if 种类=='thinking_delta' and 内容['type']=='reasoning':
            文本=消息流翻译器.字符串(增量['thinking'] if 'thinking' in 增量 else None)
            内容块.追加文本(文本)
            return {'type':'reasoning-delta','index':内容块.序号,'text':文本}
        if 种类=='signature_delta' and 内容['type']=='reasoning':
            内容块.追加签名(消息流翻译器.字符串(增量['signature'] if 'signature' in 增量 else None))
            return None
        if 种类=='input_json_delta' and 内容['type']=='tool-call':
            参数增量=消息流翻译器.字符串(增量['partial_json'] if 'partial_json' in 增量 else None)
            内容块.追加参数(参数增量)
            return {'type':'tool-call-delta','index':内容块.序号,'id':内容['id'],'argumentsDelta':参数增量}
        消息流翻译器.畸形('不支持的增量 '+str(种类)+'，块类型为 '+内容['type'])

    def 翻译(自身,事件流:object):
        '逐事件交出 Harness 流协议块'
        for 事件 in 事件流:
            类型=事件['type'] if 'type' in 事件 else None
            #message_start 只能出现一次，并记下起始用量
            if 类型=='message_start':
                if 自身.已开始:
                    自身.畸形('重复的 message_start')
                开始消息=回放工具.对象(事件['message'] if 'message' in 事件 else None)
                自身.用量.累加(开始消息['usage'] if 'usage' in 开始消息 else None)
                自身.已开始=True
                continue
            if 类型 not in ('content_block_start','content_block_delta','content_block_stop','message_delta','message_stop'):
                continue
            if not 自身.已开始:
                自身.畸形('事件出现在 message_start 之前')
            #开块时线路下标映射到本流块号，起始文本或工具名随即发出
            if 类型=='content_block_start':
                yield from 自身.开出块(事件)
            #增量追加到已开的块，stop 时封块并把工具参数写回
            elif 类型=='content_block_delta' or 类型=='content_block_stop':
                yield from 自身.推进块(事件,类型)
            #message_delta 带停止原因，用量有则累加
            elif 类型=='message_delta':
                增量=回放工具.对象(事件['delta'] if 'delta' in 事件 else None)
                停止=增量['stop_reason'] if 'stop_reason' in 增量 else None
                if 停止 is not None:
                    自身.原因=自身.停止原因(停止)
                if 'usage' in 事件:
                    自身.用量.累加(事件['usage'])
            #message_stop 要求每块已关，再发 usage 与 finish
            else:
                yield from 自身.收尾()
                return
        raise 语言模型错误('DeepSeek 消息流在 message_stop 之前结束','STREAM_CLOSED')

    def 开出块(自身,事件:dict):
        '开一条块，并立刻发出起始文本或工具调用头'
        线路下标=自身.取下标(事件)
        if 线路下标 in 自身.块表 or 自身.原因 is not None:
            自身.畸形('块在结算之后开始，或重复了下标')
        内容块=自身.开块(事件,线路下标)
        内容=内容块.内容
        yield {'type':'block-start','index':内容块.序号,'blockType':内容['type']}
        if 内容['type']=='text' or 内容['type']=='reasoning':
            if 内容['text']:
                yield {
                    'type':'text-delta' if 内容['type']=='text' else 'reasoning-delta',
                    'index':内容块.序号,
                    'text':内容['text'],
                }
        else:
            yield {'type':'tool-call-delta','index':内容块.序号,'id':内容['id'],'name':内容['name'],'argumentsDelta':''}

    def 推进块(自身,事件:dict,类型:str):
        '增量或停止'
        线路下标=自身.取下标(事件)
        内容块=自身.块表[线路下标] if 线路下标 in 自身.块表 else None
        if 内容块 is None or 内容块.已封:
            自身.畸形('增量或停止时没有打开的块')
        if 类型=='content_block_delta':
            块结果=自身.增量(内容块,事件['delta'] if 'delta' in 事件 else None)
            if 块结果 is not None:
                yield 块结果
        else:
            内容块.封块()
            yield {'type':'block-end','index':内容块.序号,'block':dict(内容块.内容)}

    def 收尾(自身):
        '校验块都已结算，再交用量与结束原因'
        if 自身.原因 is None or any(not 内容块.已封 for 内容块 in 自身.块表.values()):
            自身.畸形('message_stop 时块尚未结算，或缺少停止原因')
        if len(自身.块表)==0 and 自身.原因['kind']=='stop':
            raise 语言模型错误('DeepSeek 消息没有返回内容','EMPTY_RESPONSE')
        if 自身.原因['kind']!='max-tokens':
            for 内容块 in 自身.块表.values():
                内容=内容块.内容
                if 内容['type']!='tool-call':
                    continue
                try:
                    解析=json.loads(内容['arguments'])
                except Exception:
                    自身.畸形('工具输入不是合法 JSON')
                回放工具.对象(解析)
        yield {'type':'usage','usage':自身.用量.结算()}
        yield {
            'type':'finish',
            'reason':自身.原因,
            'replayState':回放工具.构造(自身.模型,[内容块.回放 for 内容块 in 自身.块表.values()]),
        }
