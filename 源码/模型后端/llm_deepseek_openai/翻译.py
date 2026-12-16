'把 DeepSeek 的 OpenAI 兼容 SSE 增量翻译成 harness 流式块。块号按首次出现分配，工具调用按自带 index 归到同一块。'
import json#工具参数是 JSON 字符串
from ...基础设施.通用工具 import 紧凑json编码#参数回解后重新序列化
from ..llm import 语言模型错误 as 大模型错误
from ..llm import 调用标识#调用身份

__all__=('畸形','翻译','停止原因')

停止词={
    'stop':{'kind':'stop'},
    'length':{'kind':'max-tokens'},
    'tool_calls':{'kind':'tool-calls'},
}

用量键={
    #prompt_cache_hit_tokens 是 prompt_tokens 的子集，不能加进总数
    'prompt_tokens':'inputTokens',
    'completion_tokens':'outputTokens',
    'prompt_cache_hit_tokens':'cacheReadTokens',
}


def 畸形(细节):
    '流畸形'
    raise 大模型错误('DeepSeek OpenAI 兼容流：'+细节,'MALFORMED_RESPONSE')


def 停止原因(原始):
    'finish_reason 到 harness 结束原因'
    命中=停止词.get(原始)
    if 命中 is None:
        raise 大模型错误('DeepSeek OpenAI 兼容流不支持结束原因 '+str(原始),'MALFORMED_RESPONSE')
    return 命中


def 更新用量(用量,原始):
    '累加用量字段'
    if not isinstance(原始,dict):
        return
    for 线路,本名 in 用量键.items():
        值=原始.get(线路)
        if 值 is None:
            continue
        if (not isinstance(值,int)) or isinstance(值,bool) or 值<0:
            畸形('无效的 '+线路)
        用量[本名]=值


def 翻译(增量流):
    '把已解码的 SSE 数据字典逐条译成 harness 流协议'
    已开块=[]#每项 {index, kind, buffer}
    块号={}#kind 到块号
    工具块={}#工具调用下标到块号
    用量={'inputTokens':0,'outputTokens':0}
    原因=None

    def 开块(种类,工具下标=None):
        '按需开一个新块，返回块号'
        if 工具下标 is not None and 工具下标 in 工具块:
            return 工具块[工具下标]
        号=len(已开块)
        已开块.append({'index':号,'kind':种类,'buffer':''})
        if 工具下标 is None:
            块号[种类]=号
        else:
            工具块[工具下标]=号
        return 号

    for 数据 in 增量流:
        选择列表=数据.get('choices')
        if isinstance(选择列表,list):
            for 选择 in 选择列表:
                if not isinstance(选择,dict):
                    畸形('choices 成员不是对象')
                增量=选择.get('delta') or {}
                结束=选择.get('finish_reason')

                #推理内容先到，文本后到。两段各自成块，互不覆盖
                推理文本=增量.get('reasoning_content')
                if isinstance(推理文本,str) and len(推理文本)>0:
                    if 'reasoning' not in 块号:
                        号=开块('reasoning')
                        yield {'type':'block-start','index':号,'blockType':'reasoning'}
                    已开块[块号['reasoning']]['buffer']+=推理文本
                    yield {'type':'reasoning-delta','index':块号['reasoning'],'text':推理文本}

                文本=增量.get('content')
                if isinstance(文本,str) and len(文本)>0:
                    if 'text' not in 块号:
                        号=开块('text')
                        yield {'type':'block-start','index':号,'blockType':'text'}
                    已开块[块号['text']]['buffer']+=文本
                    yield {'type':'text-delta','index':块号['text'],'text':文本}

                工具增量=增量.get('tool_calls')
                if isinstance(工具增量,list):
                    for 项 in 工具增量:
                        if not isinstance(项,dict):
                            畸形('tool_calls 成员不是对象')
                        下标=项.get('index')
                        if (not isinstance(下标,int)) or isinstance(下标,bool) or 下标<0:
                            畸形('工具调用下标非法')
                        函数=项.get('function') or {}
                        是新的=下标 not in 工具块
                        if 是新的:
                            号=开块('tool-call',下标)
                            yield {'type':'block-start','index':号,'blockType':'tool-call'}
                        号=工具块[下标]
                        片段=函数.get('arguments')
                        参数增量=片段 if isinstance(片段,str) else ''
                        if isinstance(片段,str):
                            已开块[号]['buffer']+=片段
                        标识=项.get('id')
                        负载={'type':'tool-call-delta','index':号,'id':调用标识(标识 if isinstance(标识,str) else ''),'argumentsDelta':参数增量}
                        名字=函数.get('name')
                        if isinstance(名字,str) and len(名字)>0:
                            负载['name']=名字
                            if 已开块[号].get('name') is None:
                                已开块[号]['name']=名字
                        if 负载['id']=='' and 已开块[号].get('id') is not None:
                            负载['id']=已开块[号]['id']
                        elif 负载['id']!='':
                            已开块[号]['id']=负载['id']
                        yield 负载

                if 结束 is not None:
                    原因=停止原因(结束)
        if 数据.get('usage') is not None:
            更新用量(用量,数据['usage'])

    if 原因 is None:
        raise 大模型错误('DeepSeek OpenAI 兼容流在结束前断开','STREAM_CLOSED')

    #收尾：按块号升序关闭，保证 block-end 与 block-start 顺序一致
    for 项 in sorted(已开块,key=lambda 项:项['index']):
        种类=项['kind']
        if 种类=='text':
            yield {'type':'block-end','index':项['index'],'block':{'type':'text','text':项['buffer']}}
        elif 种类=='reasoning':
            yield {'type':'block-end','index':项['index'],'block':{'type':'reasoning','text':项['buffer']}}
        else:
            名字=项.get('name') or ''
            标识=项.get('id')
            if not isinstance(标识,str) or len(标识)==0 or len(名字)==0:
                畸形('工具调用缺少 id 或名字')
            try:
                解析=json.loads(项['buffer']) if len(项['buffer'])>0 else {}
            except Exception:
                畸形('工具参数不是合法 JSON')
            if not isinstance(解析,dict):
                畸形('工具参数不是对象')
            yield {'type':'block-end','index':项['index'],'block':{'type':'tool-call','id':调用标识(标识),'name':名字,'arguments':紧凑json编码(解析)}}

    if len(已开块)==0 and 原因['kind']=='stop':
        raise 大模型错误('DeepSeek OpenAI 兼容线路返回了没有内容的完成响应','EMPTY_RESPONSE')

    用量['totalTokens']=用量['inputTokens']+用量['outputTokens']
    yield {'type':'usage','usage':用量}
    yield {'type':'finish','reason':原因}
