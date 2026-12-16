'为配置面的「获取可用模型」动作回答这个提供方能服务哪些模型'
import json,math
from json import JSONDecodeError
from urllib.error import HTTPError,URLError
from urllib.request import Request,urlopen
from .. import llm
from ..llm import 语言模型错误 as 大模型错误
from .目录 import 目录模型

__all__=('发现模型','可询问协议','回复字节上限')#仅中文公开名

可询问协议=frozenset(['openai-completions','openai-responses'])
回复字节上限=4*1024*1024

def 容量(*候选列表):
    '列表条目上的正整数字段，缺席或不可用则为 None。入口处排除 bool'
    for 候选 in 候选列表:
        if isinstance(候选,bool):
            continue
        if isinstance(候选,int) and 候选>0:
            return 候选
        if isinstance(候选,float) and 候选>0 and 候选.is_integer():
            return int(候选)
    return None

def 标签(*候选列表):
    '列表条目上的非空字符串字段，或 None'
    for 候选 in 候选列表:
        if isinstance(候选,str) and len(候选)>0:
            return 候选
    return None

def 列表网址(基址):
    '把端点基址与列表路径拼起来。先剥掉全部尾斜杠'
    去尾=基址
    while 去尾.endswith('/'):
        去尾=去尾[:-1]
    return 去尾+'/models'

def 有界读取(响应,网址):
    '读回复正文，拒绝超出上限的。响应是 urllib HTTPResponse'
    def 超限():
        '超限错误'
        return 大模型错误(f'{网址} 的回复超过 {回复字节上限} 字节','DISCOVERY_FAILED')
    响应头=响应.headers
    if 'Content-Length' in 响应头:
        声明原文=响应头['Content-Length']
    else:
        声明原文=None
    #头里的长度不是数字就当未知，改按块累计
    try:
        声明=float(声明原文) if 声明原文 is not None else float('nan')
    except (TypeError,ValueError):
        声明=float('nan')
    if math.isfinite(声明) and 声明>回复字节上限:
        raise 超限()
    块列表=[]
    合计=0
    try:
        while True:
            响应块=响应.read(65536)
            if len(响应块)==0:
                break
            合计+=len(响应块)
            if 合计>回复字节上限:
                raise 超限()
            块列表.append(响应块)
    finally:
        响应.close()
    return b''.join(块列表).decode('utf-8')

def 读取列表(正文):
    '读一份 OpenAI 兼容列表回复。正文是 JSON 对象 dict'
    if 'data' not in 正文:
        raise 大模型错误(
            '端点的模型列表没有 data 数组，请手工填写这个提供方的模型',
            'DISCOVERY_FAILED',
        )
    数据=正文['data']
    if not isinstance(数据,list):
        raise 大模型错误(
            '端点的模型列表没有 data 数组，请手工填写这个提供方的模型',
            'DISCOVERY_FAILED',
        )
    模型列表=[]
    #没有 id 的条目丢掉，不中断整份列表
    for 原始 in 数据:
        if not isinstance(原始,dict):
            continue
        标识=标签(原始['id'] if 'id' in 原始 else None)
        if 标识 is None:
            continue
        名字=标签(
            原始['name'] if 'name' in 原始 else None,
            原始['display_name'] if 'display_name' in 原始 else None,
        )
        窗口=容量(
            原始['context_window'] if 'context_window' in 原始 else None,
            原始['context_length'] if 'context_length' in 原始 else None,
        )
        上限=容量(
            原始['max_output_tokens'] if 'max_output_tokens' in 原始 else None,
            原始['max_tokens'] if 'max_tokens' in 原始 else None,
        )
        候选={'id':标识}
        if 名字 is not None:
            候选['name']=名字
        if 窗口 is not None:
            候选['contextWindow']=窗口
        if 上限 is not None:
            候选['maxTokens']=上限
        模型列表.append(候选)
    return 模型列表

def 可用探测密钥(原始):
    '接受一把探测密钥，或在头造出之前拒绝它'
    判定=llm.规范化密钥(原始)
    if 判定.通过:
        return 判定.修剪后密钥#通过则返回修剪后的，头里只带这一把
    原因=判定.原因
    if 原因=='empty':
        文案='这个提供方的 API 密钥是空的；请在模型页填写，或清空后做未认证探测'
    else:
        文案='这个提供方的 API 密钥含有 HTTP 头无法携带的字符；请只粘贴原始密钥'
    raise 大模型错误(文案,llm.非法凭证码)

def 发现模型(请求,已存密钥=None):
    '询问一个草稿提供方端点它所通告的模型。请求为配置面发现 dict'
    提供方=请求['provider'] if 'provider' in 请求 else None
    #点名了路由且目录已有模型，就不再问端点
    if 提供方 is not None:
        已安装=目录模型(提供方)
        if len(已安装)>0:
            结果=[]
            for 模型 in 已安装.values():
                结果.append({
                    'id':模型['id'],
                    'name':模型['name'],
                    'contextWindow':模型['contextWindow'],
                    'maxTokens':模型['maxTokens'],
                    'inputModalities':list(模型['input']),
                })
            return 结果
    基址=请求['baseURL'] if 'baseURL' in 请求 else None
    if 基址 is None or len(基址)==0:
        路由文案='' if 提供方 is None else 提供方
        raise 大模型错误(
            f'pi-ai 没有提供方 "{路由文案}" 的目录，模型只能来自端点；请设置 baseURL，或手工填写模型',
            'DISCOVERY_FAILED',
        )
    协议=请求['api'] if 'api' in 请求 else None
    #草稿没写协议时按 Completions 列表问
    if 协议 is None:
        协议='openai-completions'
    if 协议 not in 可询问协议:
        raise 大模型错误(
            f'协议 "{协议}" 没有本构建能读的模型列表，请手工填写这个提供方的模型',
            'DISCOVERY_UNSUPPORTED',
        )
    网址=列表网址(基址)
    供给=请求['apiKey'] if 'apiKey' in 请求 else None
    #草稿没给密钥才回落已存闭包。有供给必须先过规范化
    if 供给 is None and 已存密钥 is not None:
        供给=已存密钥()
    密钥=None if 供给 is None else 可用探测密钥(供给)
    请求头映射={'accept':'application/json'}
    if 密钥 is not None:
        请求头映射['authorization']='Bearer '+密钥
    请求头映射.update(llm.归属头())
    请求对象=Request(网址,headers=请求头映射,method='GET')
    try:
        响应=urlopen(请求对象)
    except HTTPError as 错误:
        状态=错误.code
        后缀='；请检查 API 密钥' if 状态==401 or 状态==403 else ''
        raise 大模型错误(f'{网址} 返回 HTTP {状态}{后缀}','DISCOVERY_FAILED')
    except URLError as 错误:
        raise 大模型错误(f'无法到达 {网址}','DISCOVERY_FAILED',{'cause':错误})
    状态=响应.status
    if 状态<200 or 状态>=300:
        后缀='；请检查 API 密钥' if 状态==401 or 状态==403 else ''
        响应.close()
        raise 大模型错误(f'{网址} 返回 HTTP {状态}{后缀}','DISCOVERY_FAILED')
    try:
        文本=有界读取(响应,网址)
    except (OSError,UnicodeDecodeError) as 错误:
        raise 错误
    try:
        正文=json.loads(文本)
    except JSONDecodeError as 错误:
        raise 大模型错误(f'{网址} 的回复不是 JSON','DISCOVERY_FAILED',{'cause':错误})
    if not isinstance(正文,dict):
        raise 大模型错误(f'{网址} 的回复不是 JSON','DISCOVERY_FAILED')
    return 读取列表(正文)
