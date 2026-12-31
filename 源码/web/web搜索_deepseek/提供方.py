'通过 Anthropic 兼容的 Messages 模型调用，使用原生 web_search_20250305 服务端工具做 DeepSeek 搜索'
from __future__ import annotations
lazy import json
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from json import JSONDecodeError as JSON解码错误
lazy from requests import Session as 会话
lazy from requests import RequestException as 请求异常
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from urllib.parse import urlparse as 解析网址
lazy from ..web import 网络错误,提供方失败,缺少凭据,搜索来源,搜索结果
if 仅类型检查:
    from ..web import 搜索请求

提供方标识='deepseek-official'
默认基址='https://api.deepseek.com/anthropic/v1'#含 /v1，再拼 /messages；不是 DEEPSEEK_BASE_URL
默认模型='deepseek-v4-flash'#Anthropic 格式，不是对话模型名
默认接口版本='2023-06-01'#anthropic-version 头
默认最大令牌=4096
默认最大使用次数=5#每次请求最多几次 web_search 服务端工具
用户代理='deepseek-harness/0.0.1'#随包版本递增

def 可解析网址(文字:object)->bool:#对齐 URL.canParse
    """基址可解析则为真（须有 scheme 与 netloc）。
    urlparse 对字串不抛"""
    if not isinstance(文字,str) or len(文字)==0:
        return False
    结果=解析网址(文字)
    return len(结果.scheme)>0 and len(结果.netloc)>0

def 引用摘要映射(块列表:list|None)->dict:
    """从每个 text 块的 citations[] 建 url → cited_text 映射。
    响应块为 dict。
    摘录在 text 块的 citation 里，按 url 键控（先出现的赢）"""
    映射={}
    if 块列表 is None:
        return 映射
    for 块 in 块列表:
        if 'type' not in 块 or 块['type']!='text':
            continue
        引用列表=块['citations'] if 'citations' in 块 else []
        for 引用 in 引用列表:
            网址=引用['url'] if 'url' in 引用 else None
            摘录=引用['cited_text'] if 'cited_text' in 引用 else None
            if 网址 is not None and len(网址)>0 and 摘录 is not None and len(摘录)>0 and 网址 not in 映射:
                映射[网址]=摘录
    return 映射

def 映射人机响应(响应:dict)->搜索结果:
    """把 DeepSeek Anthropic Messages 响应映射成规范化搜索结果。
    响应为 dict。
    web 服务拥有最终的 maxResults 截断，因此这里的 truncated 始终为 false"""
    块列表=响应['content'] if 'content' in 响应 else []
    #只认 web_search_tool_result；没有就失败，不从正文刮
    结果块列表=[]
    for 块 in 块列表:
        if 'type' in 块 and 块['type']=='web_search_tool_result':
            结果块列表.append(块)
    if len(结果块列表)==0:
        raise 提供方失败(
            'DeepSeek 没有返回 web_search_tool_result 块；这次请求可能没有触发原生网页搜索',
        )
    #url 去重；摘录用引用里先出现的 cited_text
    摘要表=引用摘要映射(块列表)
    见过的网址=set()
    来源列表=[]
    for 块 in 结果块列表:
        条目表=块['content'] if 'content' in 块 else []
        for 条目 in 条目表:
            if 'type' not in 条目 or 条目['type']!='web_search_result':
                continue
            网址=条目['url'] if 'url' in 条目 else ''
            if len(网址)==0 or 网址 in 见过的网址:
                continue
            见过的网址.add(网址)
            标题=None
            if 'title' in 条目 and 条目['title'] is not None and len(条目['title'])>0:
                标题=条目['title']
            摘要=None
            if 网址 in 摘要表 and 摘要表[网址] is not None and len(摘要表[网址])>0:
                摘要=摘要表[网址]
            发布于=None
            if 'page_age' in 条目 and 条目['page_age'] is not None and len(条目['page_age'])>0:
                发布于=条目['page_age']
            来源列表.append(搜索来源(网址,标题,摘要,发布于))
    return 搜索结果(tuple(来源列表),False)

class 深度求索官方搜索提供方:
    '选项按次快照。重定向以提供方错误拒绝'
    def __init__(自身,解析选项:可调用):
        '收下下一次操作的选项 thunk'
        自身.解析选项=解析选项
        自身.标识=提供方标识

    def 可用(自身)->bool:
        """廉价的本地可用性检查；不得发起网络调用。
        选项为 dict。
        正整数校验写在本入口，先排除 bool"""
        选项=自身.解析选项()
        字面量=选项['apiKey'] if 'apiKey' in 选项 else None
        有密钥=((字面量 is not None and len(字面量)>0) or ('resolveApiKey' in 选项 and 选项['resolveApiKey'] is not None))
        令牌=选项['maxTokens'] if 'maxTokens' in 选项 else None
        次数=选项['maxUses'] if 'maxUses' in 选项 else None
        令牌合格=(not isinstance(令牌,bool)) and isinstance(令牌,int) and 令牌>0
        次数合格=(not isinstance(次数,bool)) and isinstance(次数,int) and 次数>0
        return 有密钥 and 可解析网址(选项['baseURL'] if 'baseURL' in 选项 else None) and 令牌合格 and 次数合格

    def 搜索(自身,请求:搜索请求)->搜索结果:
        """跑一次搜索。
        整次操作一份快照"""
        选项=自身.解析选项()
        密钥=自身.获取密钥(选项)
        端点=选项['baseURL']+'/messages'
        查询=请求.查询
        #体里的键是线协议；日志和发出共用这一份，不能带密钥
        体={
            'model':选项['model'],
            'max_tokens':选项['maxTokens'],
            'messages':[{
                'role':'user',
                'content':[{'type':'text','text':'对以下查询执行网页搜索：'+查询}],
            }],
            'tools':[{'type':'web_search_20250305','name':'web_search','max_uses':选项['maxUses']}],
        }
        记请求=选项['recordRequest'] if 'recordRequest' in 选项 else None
        if 记请求 is not None:#抛错则不派发
            记请求({
                'endpoint':端点,
                'apiVersion':选项['apiVersion'],
                'body':体,
            })
        #官方要 x-api-key，兼容代理还要 Bearer
        请求头={
            'x-api-key':密钥,
            'authorization':'Bearer '+密钥,
            'anthropic-version':选项['apiVersion'],
            'content-type':'application/json',
            'accept':'application/json',
            'user-agent':用户代理,
        }
        载荷=紧凑json编码(体).encode('utf-8')#锁三参数
        连接=会话()
        响应=None
        try:
            #不跟随重定向，3xx 和其它非 2xx 都当提供方错误
            try:
                响应=连接.post(端点,data=载荷,headers=请求头,allow_redirects=False)
            except 网络错误:
                raise
            except 请求异常 as 错误:
                raise 提供方失败(f'DeepSeek 搜索请求失败: {错误}',错误)
            状态=响应.status_code
            if 状态<200 or 状态>=300:#含未跟随的重定向
                消息='DeepSeek API 错误（HTTP '+str(状态)+'）'
                try:#错误正文用 requests 读出的编码
                    解析=json.loads(响应.text)
                    if 'error' in 解析:
                        错误字段=解析['error']
                        if isinstance(错误字段,str):
                            详情=错误字段
                        elif 错误字段 is not None and 'message' in 错误字段:
                            详情=错误字段['message']
                        elif 'message' in 解析:
                            详情=解析['message']
                        else:
                            详情=None
                    elif 'message' in 解析:
                        详情=解析['message']
                    else:
                        详情=None
                    if 详情 is not None and len(详情)>0:
                        消息=详情
                except (JSON解码错误,请求异常):
                    消息=消息#读不到详情就留只有状态码的消息
                raise 提供方失败(消息)
            载荷体=json.loads(响应.text)
            return 映射人机响应(载荷体)
        except 网络错误:#映射阶段抛出的网络错误原样交出去
            raise
        except (JSON解码错误,请求异常,KeyError,TypeError) as 错误:
            raise 提供方失败(f'DeepSeek 返回的响应正文无法处理: {错误}',错误)
        finally:
            if 响应 is not None:
                响应.close()
            连接.close()

    def 获取密钥(自身,选项:dict)->str:
        """解析一次操作的凭证。
        调用方快照使密钥与发往的端点来自同一段配置。
        解析器已是同步"""
        字面量=选项['apiKey'] if 'apiKey' in 选项 else None
        if 字面量 is not None and len(字面量)>0:
            return 字面量
        解析器=选项['resolveApiKey'] if 'resolveApiKey' in 选项 else None
        try:
            if 解析器 is None:
                解析出的密钥=None
            else:
                解析出的密钥=解析器()
        except 网络错误 as 错误:
            raise 提供方失败('DeepSeek 搜索凭据解析失败：'+str(错误),错误)
        if 解析出的密钥 is not None and len(解析出的密钥)>0:
            return 解析出的密钥
        引用=选项['apiKeyEnv'] if 'apiKeyEnv' in 选项 else None
        if 引用 is None or len(引用)==0:#空串按原来的 || 回退默认名
            引用='DEEPSEEK_API_KEY'
        raise 缺少凭据(
            f'DeepSeek 搜索没有 "{引用}" 的 API 密钥；请通过凭据服务存放'
            +'（网页的模型页会写入它），或在启动环境里导出，或在网页搜索配置里设置字面量 apiKey',
        )
