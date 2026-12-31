'把 pi-ai 助手事件翻译成 harness 流式协议'
from __future__ import annotations
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy import re
lazy from .. import llm
lazy from ..llm import 语言模型错误
lazy import pi_ai#外部依赖胶水（pi-ai SDK）
lazy from .回放 import 回放工具

__all__=('流工具',)#仅中文公开名

class 流工具:
    '派爱事件流到 harness 流式块的一比一翻译。块是线协议，保持线上键名'
    @staticmethod
    def 映射用量(用量:object)->dict:
        '映射 pi-ai 用量（推理已被 pi-ai 折进输出）'
        计数={'inputTokens':用量.input,'outputTokens':用量.output}
        #缓存读写为 0 时不占字段，避免把空缓存写进用量
        if 用量.cacheRead>0:
            计数['cacheReadTokens']=用量.cacheRead
        if 用量.cacheWrite>0:
            计数['cacheWriteTokens']=用量.cacheWrite
        return 计数

    @staticmethod
    def 分类错误(消息:str)->str:
        '按文本分类派爱错误'
        if re.search(r'\b(?:401|403)\b',消息,re.ASCII):#命中 401/403 则归认证失败
            return 'AUTH'
        if llm.异常工具.是否配额耗尽(消息):#配额措辞优先于其它 4xx
            return llm.配额耗尽码
        if re.search(r'\b429\b|rate.?limit',消息,re.I|re.ASCII):#429 或速率限制措辞
            return 'RATE_LIMIT'
        if re.search(r'\b400\b|invalid.?request',消息,re.I|re.ASCII):#400 或非法请求措辞
            return 'INVALID_REQUEST'
        if re.search(r'\b5\d\d\b',消息,re.ASCII):#5xx 归服务端
            return 'SERVER'
        if re.search(r'\btime(?:d)?\s*out\b|timeout',消息,re.I|re.ASCII):#超时措辞
            return 'TIMEOUT'
        if re.search(r'stream ended (?:before|without)\b',消息,re.I|re.ASCII):#流在 done 前结束，当传输截断
            return 'TRANSPORT'
        if re.search(r'\b(?:network|connection|socket|fetch)\b|\bECONN[A-Z]+\b',消息,re.I|re.ASCII):#网络/连接/套接字失败
            return 'TRANSPORT'
        if re.search(r'\b(?:other side closed|HTTP2 request did not get a response|WebSocket closed unexpectedly)\b',消息,re.I|re.ASCII):#对端关闭、HTTP2 无响应、WebSocket 意外关闭
            return 'TRANSPORT'
        if re.search(r'\bterminated\b|premature close',消息,re.I|re.ASCII):#进程被终止或过早关闭
            return 'TRANSPORT'
        return 'PI_AI_ERROR'#其余派爱错误

    @classmethod
    def 映射停止原因(类,消息:object,上下文窗口:object=None)->dict|None:
        '把终止派爱事件映射成 harness 结束原因'
        派溢出=pi_ai.isContextOverflow(消息,上下文窗口)
        结束原因=消息.stopReason
        错误消息=消息.errorMessage#SDK 对象字段，缺席为 None
        线束溢出=结束原因=='error' and 错误消息 is not None and llm.异常工具.是否上下文窗口溢出(错误消息)
        #派爱判定或 harness 措辞任一命中都当上下文溢出
        if 派溢出 or 线束溢出:
            文案=错误消息 if 错误消息 is not None else f'模型 "{消息.model}" 的上下文放不下这次请求'
            return {'kind':'error','failure':{'message':文案,'code':llm.上下文窗口溢出码}}
        #正常完成但没有内容块时改报空响应，不能当 stop
        if 结束原因=='stop':
            if len(消息.content)==0:
                return {
                    'kind':'error',
                    'failure':{
                        'message':f'模型 "{消息.model}" 返回了没有内容的完成响应',
                        'code':llm.空响应码,
                    },
                }
            return {'kind':'stop'}
        if 结束原因=='length':#输出触达长度上限
            return {'kind':'max-tokens'}
        if 结束原因=='toolUse':#模型要调工具
            return {'kind':'tool-calls'}
        if 结束原因=='aborted':#上游流被中止，带 ABORTED 失败事实
            文案=错误消息 if 错误消息 is not None else '派爱流已中止'
            return {'kind':'aborted','failure':{'message':文案,'code':'ABORTED'}}
        if 结束原因=='error':#其余错误按文案再分类稳定码
            文本=错误消息 if 错误消息 is not None else '派爱流失败'
            return {'kind':'error','failure':{'message':文本,'code':类.分类错误(文本)}}
        return None#封闭联合之外

    @classmethod
    def 转流块(类,事件列表:object,上下文窗口:object=None,请求模型:str|None=None):
        '把 pi-ai 事件流翻译成 StreamChunk。事件为 SDK 对象'
        工具标识={}
        已终止=False
        #start 没有对应块；done 和 error 翻译完就结束
        for 事件 in 事件列表:
            类型=事件.type
            下标=事件.contentIndex
            if 类型=='start':
                continue
            if 类型=='text_start':
                yield {'type':'block-start','index':下标,'blockType':'text'}
                continue
            if 类型=='text_delta':
                yield {'type':'text-delta','index':下标,'text':事件.delta}
                continue
            if 类型=='text_end':
                yield {'type':'block-end','index':下标,'block':{'type':'text','text':事件.content}}
                continue
            if 类型=='thinking_start':
                yield {'type':'block-start','index':下标,'blockType':'reasoning'}
                continue
            if 类型=='thinking_delta':
                yield {'type':'reasoning-delta','index':下标,'text':事件.delta}
                continue
            if 类型=='thinking_end':
                yield {'type':'block-end','index':下标,'block':{'type':'reasoning','text':事件.content}}
                continue
            #从 partial 记下 id 和名字，后面的参数增量要靠它们
            if 类型=='toolcall_start':
                部分=事件.partial
                部分内容=部分.content if 部分 is not None else None
                部分块=None
                if 部分内容 is not None and 下标 is not None and 下标<len(部分内容):
                    部分块=部分内容[下标]
                调用=''
                名字=''
                部分类型=部分块.type if 部分块 is not None else None
                if 部分类型=='toolCall':
                    调用=部分块.id
                    名字=部分块.name
                工具标识[下标]={'id':调用,'name':名字}
                yield {'type':'block-start','index':下标,'blockType':'tool-call'}
                continue
            #有非空名字才写进增量，空名字省略
            if 类型=='toolcall_delta':
                已知=工具标识[下标] if 下标 in 工具标识 else None
                增量={'type':'tool-call-delta','index':下标,'id':llm.标识构造工具.调用标识('' if 已知 is None else 已知['id']),'argumentsDelta':事件.delta}
                if 已知 is not None and len(已知['name'])>0:
                    增量['name']=已知['name']
                yield 增量
                continue
            #参数在结束时序列化回原始 JSON
            if 类型=='toolcall_end':
                工具调用=事件.toolCall
                yield {
                    'type':'block-end',
                    'index':下标,
                    'block':{
                        'type':'tool-call',
                        'id':llm.标识构造工具.调用标识(工具调用.id),
                        'name':工具调用.name,
                        'arguments':紧凑json编码(工具调用.arguments),
                    },
                }
                continue
            #正常结束先发用量，再发 finish，并带上回放状态
            if 类型=='done':
                助手=事件.message
                yield {'type':'usage','usage':类.映射用量(助手.usage)}
                yield {'type':'finish','reason':类.映射停止原因(助手,上下文窗口),'replayState':回放工具.转派回放状态(助手,请求模型)}
                已终止=True
                return
            #流内错误先发用量再发 finish，不带回放状态
            if 类型=='error':
                错误=事件.error
                yield {'type':'usage','usage':类.映射用量(错误.usage)}
                yield {'type':'finish','reason':类.映射停止原因(错误,上下文窗口)}
                已终止=True
                return
        if not 已终止:
            raise 语言模型错误('派爱事件流在结束前断开','STREAM_CLOSED')
