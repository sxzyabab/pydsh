'把 DeepSeek 的 OpenAI 兼容 SSE 增量翻译成 harness 流式块。块号按首次出现分配，工具调用按自带 index 归到同一块。'
from __future__ import annotations
import json#工具参数是逐段 JSON 文本
from ...基础设施.通用工具 import 紧凑json编码#参数回解后重新序列化
from ..llm import 语言模型错误
from ..llm import 标识构造工具#调用身份

__all__=('流翻译器',)

停止词={
    'stop':{'kind':'stop'},
    'length':{'kind':'max-tokens'},
    'tool_calls':{'kind':'tool-calls'},
}

用量键=frozendict({
    #prompt_cache_hit_tokens 是 prompt_tokens 的子集，不能加进总数
    'prompt_tokens':'inputTokens',
    'completion_tokens':'outputTokens',
    'prompt_cache_hit_tokens':'cacheReadTokens',
})

class 流内容块:
    '一条正在组装的响应块。缓冲是文本或工具参数原文，封块时才写回'
    def __init__(自身,序号:int,种类:str):
        '记下块号与种类，其余留空'
        自身.序号=序号
        自身.种类=种类
        自身.缓冲=''
        自身.名字=None
        自身.标识=None

class 用量累加:
    '一次流的累计令牌用量。交出时按 harness 用量块原键'
    def __init__(自身):
        '从零开始'
        自身.计数={'inputTokens':0,'outputTokens':0}

    def 累加(自身,原始:object):
        '累加用量字段；非法值当场畸形'
        if not isinstance(原始,dict):
            return
        for 线路,本名 in 用量键.items():
            用量值=原始.get(线路)
            if 用量值 is None:
                continue
            if (not isinstance(用量值,int)) or isinstance(用量值,bool) or 用量值<0:
                流翻译器.畸形('无效的 '+线路)
            自身.计数[本名]=用量值

    def 结算(自身)->dict:
        '补上总量后交出用量块'
        自身.计数['totalTokens']=自身.计数['inputTokens']+自身.计数['outputTokens']
        return 自身.计数

class 流翻译器:
    '把已解码的 SSE 数据字典逐条译成 harness 流协议'
    def __init__(自身):
        '从空块表与零用量开始'
        自身.块表=[]
        自身.种类块号={}
        自身.工具块号={}
        自身.用量=用量累加()
        自身.原因=None

    @staticmethod
    def 畸形(细节:str):
        '流畸形'
        raise 语言模型错误('DeepSeek OpenAI 兼容流：'+细节,'MALFORMED_RESPONSE')

    @staticmethod
    def 停止原因(原始:object)->dict:
        'finish_reason 到 harness 结束原因'
        命中=停止词.get(原始)
        if 命中 is None:
            raise 语言模型错误('DeepSeek OpenAI 兼容流不支持结束原因 '+str(原始),'MALFORMED_RESPONSE')
        return 命中

    def 开块(自身,种类:str,工具下标:int|None=None)->int:
        '按需开一个新块，返回块号'
        if 工具下标 is not None and 工具下标 in 自身.工具块号:
            return 自身.工具块号[工具下标]
        号=len(自身.块表)
        自身.块表.append(流内容块(号,种类))
        if 工具下标 is None:
            自身.种类块号[种类]=号
        else:
            自身.工具块号[工具下标]=号
        return 号

    def 译推理与文本(自身,增量:dict):
        '推理内容先到，文本后到。两段各自成块，互不覆盖'
        推理文本=增量.get('reasoning_content')
        if isinstance(推理文本,str) and len(推理文本)>0:
            if 'reasoning' not in 自身.种类块号:
                号=自身.开块('reasoning')
                yield {'type':'block-start','index':号,'blockType':'reasoning'}
            内容块=自身.块表[自身.种类块号['reasoning']]
            内容块.缓冲+=推理文本
            yield {'type':'reasoning-delta','index':内容块.序号,'text':推理文本}
        文本=增量.get('content')
        if isinstance(文本,str) and len(文本)>0:
            if 'text' not in 自身.种类块号:
                号=自身.开块('text')
                yield {'type':'block-start','index':号,'blockType':'text'}
            内容块=自身.块表[自身.种类块号['text']]
            内容块.缓冲+=文本
            yield {'type':'text-delta','index':内容块.序号,'text':文本}

    def 译工具调用(自身,工具增量:list):
        '工具调用的参数按自带 index 归到同一块，身份与名字先到者生效'
        for 项 in 工具增量:
            if not isinstance(项,dict):
                自身.畸形('tool_calls 成员不是对象')
            下标=项.get('index')
            if (not isinstance(下标,int)) or isinstance(下标,bool) or 下标<0:
                自身.畸形('工具调用下标非法')
            函数=项.get('function') or {}
            if 下标 not in 自身.工具块号:
                号=自身.开块('tool-call',下标)
                yield {'type':'block-start','index':号,'blockType':'tool-call'}
            内容块=自身.块表[自身.工具块号[下标]]
            片段=函数.get('arguments')
            参数增量=片段 if isinstance(片段,str) else ''
            if isinstance(片段,str):
                内容块.缓冲+=片段
            标识=项.get('id')
            负载={
                'type':'tool-call-delta',
                'index':内容块.序号,
                'id':标识构造工具.调用标识(标识 if isinstance(标识,str) else ''),
                'argumentsDelta':参数增量,
            }
            名字=函数.get('name')
            if isinstance(名字,str) and len(名字)>0:
                负载['name']=名字
                if 内容块.名字 is None:
                    内容块.名字=名字
            if 负载['id']=='' and 内容块.标识 is not None:
                负载['id']=内容块.标识
            elif 负载['id']!='':
                内容块.标识=负载['id']
            yield 负载

    def 译选择(自身,选择:object):
        '一条 choice 的增量与结束原因'
        if not isinstance(选择,dict):
            自身.畸形('choices 成员不是对象')
        增量=选择.get('delta') or {}
        yield from 自身.译推理与文本(增量)
        工具增量=增量.get('tool_calls')
        if isinstance(工具增量,list):
            yield from 自身.译工具调用(工具增量)
        结束=选择.get('finish_reason')
        if 结束 is not None:
            自身.原因=自身.停止原因(结束)

    def 收尾(自身):
        '按块号升序关闭，保证 block-end 与 block-start 顺序一致'
        if 自身.原因 is None:
            raise 语言模型错误('DeepSeek OpenAI 兼容流在结束前断开','STREAM_CLOSED')
        for 内容块 in 自身.块表:
            if 内容块.种类=='text':
                yield {'type':'block-end','index':内容块.序号,'block':{'type':'text','text':内容块.缓冲}}
            elif 内容块.种类=='reasoning':
                yield {'type':'block-end','index':内容块.序号,'block':{'type':'reasoning','text':内容块.缓冲}}
            else:
                名字=内容块.名字 or ''
                标识=内容块.标识
                if not isinstance(标识,str) or len(标识)==0 or len(名字)==0:
                    自身.畸形('工具调用缺少 id 或名字')
                try:
                    解析=json.loads(内容块.缓冲) if len(内容块.缓冲)>0 else {}
                except Exception:
                    自身.畸形('工具参数不是合法 JSON')
                if not isinstance(解析,dict):
                    自身.畸形('工具参数不是对象')
                yield {'type':'block-end','index':内容块.序号,'block':{'type':'tool-call','id':标识构造工具.调用标识(标识),'name':名字,'arguments':紧凑json编码(解析)}}
        if len(自身.块表)==0 and 自身.原因['kind']=='stop':
            raise 语言模型错误('DeepSeek OpenAI 兼容线路返回了没有内容的完成响应','EMPTY_RESPONSE')
        yield {'type':'usage','usage':自身.用量.结算()}
        yield {'type':'finish','reason':自身.原因}

    def 翻译(自身,增量流:object):
        '把已解码的 SSE 数据字典逐条译成 harness 流协议'
        for 数据 in 增量流:
            选择列表=数据.get('choices')
            if isinstance(选择列表,list):
                for 选择 in 选择列表:
                    yield from 自身.译选择(选择)
            if 数据.get('usage') is not None:
                自身.用量.累加(数据['usage'])
        yield from 自身.收尾()
