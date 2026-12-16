'DeepSeek 的 OpenAI 兼容适配器，字段差异以官方文档为准。HTTP、SSE 与错误分类交给 openai SDK，本文件只做协议翻译与调度。'
from dataclasses import dataclass as 数据类
from openai import OpenAI as 开放客户端#官方 OpenAI SDK
from openai import APIStatusError as 接口状态错误,APIConnectionError as 接口连接错误,APITimeoutError as 接口超时错误#可分类的 SDK 异常
from ...工具.超时 import 空闲看门狗,取超时
from ..llm import 语言模型错误 as 大模型错误,适配器准备,配额耗尽
from .翻译 import 翻译#SSE 增量翻译
from .序列化 import 序列化#请求序列化

__all__=('深求开放适配器',)

流空闲超时码='DEEPSEEK_OPENAI_IDLE'


def 增量字段(增量,名):
    '读一个增量字段；DeepSeek 的 reasoning_content 不在 SDK 声明里，走 model_extra'
    直接=getattr(增量,名,None)
    if 直接 is not None:
        return 直接
    额外=getattr(增量,'model_extra',None)
    if isinstance(额外,dict):
        return 额外.get(名)
    return None


def 分类接口错误(错误):
    '把 openai SDK 的异常折成 harness 失败码'
    状态=getattr(错误,'status_code',None)
    if isinstance(错误,接口超时错误):
        return 大模型错误('DeepSeek OpenAI 兼容线路请求超时','TIMEOUT',{'cause':错误})
    if isinstance(错误,接口连接错误):
        return 大模型错误('DeepSeek OpenAI 兼容线路连接失败','TRANSPORT',{'cause':错误})
    if isinstance(错误,接口状态错误):
        try:
            正文=错误.response.text
        except Exception:
            正文=''
        消息='DeepSeek OpenAI 兼容线路拒绝请求（'+str(状态)+'）'
        if len(正文)>0:
            消息=消息+'：'+正文
        选项={'cause':错误}
        if isinstance(状态,int):
            选项['status']=状态
        if 状态 in (401,403):
            码='AUTH'
        elif 状态==402:
            return 配额耗尽(消息,选项)
        elif 状态==429:
            码='RATE_LIMIT'
        elif 状态==400 or 状态==413:
            码='INVALID_REQUEST'
        elif isinstance(状态,int) and 状态>=500:
            码='SERVER'
        else:
            码='HTTP_'+str(状态)
        return 大模型错误(消息,码,选项)
    #兜底必须自带底层类型与内容：失败事实只留 message 与 code，cause 折进事实时会丢
    return 大模型错误(
        'DeepSeek OpenAI 兼容线路失败（'+type(错误).__name__+'：'+str(错误)+'）',
        'TRANSPORT',{'cause':错误})


@数据类(frozen=True)
class 开放钩子:
    '插件交给适配器的选项、密钥解析与展示名'
    选项:object
    解析接口密钥:object
    提供方名:str

class 深求开放适配器:
    'DeepSeek OpenAI 兼容线路的适配器'
    def __init__(自身,配置):
        '保存插件钩子'
        自身.配置=配置

    def 提供方简介(自身,提供方):
        '提供方展示'
        展示名=自身.配置.提供方名
        return {'id':提供方,'name':展示名}

    def 提供方重试政策(自身,提供方):
        '提供方政策'
        return 自身.配置.选项().重试政策

    def 列出模型(自身,提供方):
        '建议目录'
        return [
            {'provider':提供方,'id':模型['id'],'name':模型['name'],'inputModalities':list(模型['inputModalities'])}
            for 模型 in 自身.配置.选项().模型
        ]

    def 解析模型(自身,提供方,模型):
        '解析精确模型'
        连接=自身.配置.选项()
        条目=None
        for 候选 in 连接.模型:
            if 候选['id']==模型:
                条目=候选
                break
        if 条目 is None:
            raise 大模型错误('提供方 "'+提供方+'" 没有模型 "'+模型+'"','UNKNOWN_MODEL')
        信息={
            'provider':提供方,
            'id':模型,
            'name':条目['name'],
            'inputModalities':list(条目['inputModalities']),
            'context':{'contextWindow':条目['contextWindow']},
            'systemPromptUpdate':'in-history',
            'reasoning':{'efforts':[{'id':档,'name':档} for 档 in ('off','low','high','max')]},
        }
        if 条目.get('description') is not None:
            信息['description']=条目['description']
        if 条目.get('maxTokens') is not None:
            信息['defaultMaxTokens']=条目['maxTokens']
        return 信息

    def 准备调用(自身,提供方,模型):
        '把元数据与派发绑到同一代连接'
        连接=自身.配置.选项()
        def 本代流(选项):
            '用本代连接发流'
            return 自身.生成(选项,连接)
        return 适配器准备(自身.解析模型(提供方,模型),本代流)

    def 流式(自身,选项):
        '流式调用'
        return 自身.生成(选项,自身.配置.选项())

    def 生成(自身,选项,连接):
        '看门狗包裹的流。空闲到点抛超时'
        看门狗=空闲看门狗(连接.流空闲超时毫秒,流空闲超时码)
        迭代=自身._请求(选项,连接,看门狗)
        try:
            while True:
                下一步=看门狗.取下一块(迭代)
                if 下一步['done']:
                    return
                yield 下一步['value']
        except Exception as 错误:
            if 取超时(错误,流空闲超时码) is not None or 取超时(看门狗,流空闲超时码) is not None:
                raise 大模型错误('DeepSeek OpenAI 兼容线路空闲超时','TIMEOUT',{'cause':错误})
            if isinstance(错误,大模型错误):
                raise
            raise 分类接口错误(错误)
        finally:
            看门狗.释放()
            try:
                迭代.close()
            except Exception:
                pass#流已结束或已抛出失败；关闭时的异常不能顶替原结局

    def _请求(自身,选项,连接,看门狗):
        '一次 /chat/completions 流式请求'
        请求体=序列化(选项,连接,选项['messages'])
        #thinking 不在 OpenAI SDK 的声明参数里，必须走 extra_body 才能到达线路
        额外体={}
        if 'thinking' in 请求体:
            额外体['thinking']=请求体.pop('thinking')
        密钥=自身.配置.解析接口密钥(连接)
        看门狗.刷新活动时刻()
        客户端=开放客户端(base_url=连接.基址,api_key=密钥,max_retries=0)
        try:
            if len(额外体)>0:
                流=客户端.chat.completions.create(extra_body=额外体,**请求体)
            else:
                流=客户端.chat.completions.create(**请求体)
        except Exception as 错误:
            raise 分类接口错误(错误)
        yield from 翻译(自身._增量读取(流,看门狗))

    def _增量读取(自身,流,看门狗):
        '把 SDK 的 chunk 对象摊平成翻译要的字典'
        for 块 in 流:
            看门狗.刷新活动时刻()
            数据={'choices':[]}
            #用量挂在 chunk 上，先抄成翻译要的 usage
            用量=getattr(块,'usage',None)
            if 用量 is not None:
                数据['usage']={
                    'prompt_tokens':getattr(用量,'prompt_tokens',None),
                    'completion_tokens':getattr(用量,'completion_tokens',None),
                    'prompt_cache_hit_tokens':getattr(用量,'prompt_cache_hit_tokens',None),
                }
            #每个 choice 的 delta 再摊成 content、reasoning_content 与 tool_calls
            for 选择 in (getattr(块,'choices',None) or []):
                增量字典={}
                增量=getattr(选择,'delta',None)
                if 增量 is not None:
                    文本=增量字段(增量,'content')
                    if isinstance(文本,str):
                        增量字典['content']=文本
                    推理=增量字段(增量,'reasoning_content')
                    if isinstance(推理,str):
                        增量字典['reasoning_content']=推理
                    工具列表=getattr(增量,'tool_calls',None)
                    if 工具列表:
                        收集=[]
                        for 工具 in 工具列表:
                            函数=getattr(工具,'function',None)
                            收集.append({
                                'index':getattr(工具,'index',0),
                                'id':getattr(工具,'id',None),
                                'function':{
                                    'name':getattr(函数,'name',None) if 函数 is not None else None,
                                    'arguments':getattr(函数,'arguments',None) if 函数 is not None else None,
                                },
                            })
                        增量字典['tool_calls']=收集
                数据['choices'].append({'delta':增量字典,'finish_reason':getattr(选择,'finish_reason',None)})
            yield 数据
