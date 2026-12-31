'为配置面的「获取可用模型」动作回答这个提供方能服务哪些模型'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,math
lazy from json import JSONDecodeError
lazy from dataclasses import dataclass as 数据类
lazy from urllib.error import HTTPError,URLError
lazy from urllib.request import Request,urlopen
lazy from .. import llm
lazy from ..llm import 语言模型错误
lazy from .目录 import 目录工具

@数据类(frozen=True)
class 发现到的模型:
    '端点关于自身报告的一个模型。交给发现请求方时组回驼峰键'
    标识:str
    名称:object=None
    上下文窗口:object=None
    最大输出:object=None
    输入模态:object=None

    def 成字典(自身)->dict:
        '发现请求的线上形状：缺席的可选字段不写'
        结果={'id':自身.标识}
        if 自身.名称 is not None:
            结果['name']=自身.名称
        if 自身.上下文窗口 is not None:
            结果['contextWindow']=自身.上下文窗口
        if 自身.最大输出 is not None:
            结果['maxTokens']=自身.最大输出
        if 自身.输入模态 is not None:
            结果['inputModalities']=list(自身.输入模态)
        return 结果

__all__=('发现工具','发现到的模型','可询问协议','回复字节上限')#仅中文公开名
可询问协议=frozenset(['openai-completions','openai-responses'])
回复字节上限=4*1024*1024

class 发现工具:
    '对草稿提供方端点做一次模型列表探询'
    @staticmethod
    def 容量(*候选列表:object)->int|None:
        '列表条目上的正整数字段，缺席或不可用则为 None。入口处排除 bool'
        for 候选 in 候选列表:
            if isinstance(候选,bool):
                continue
            if isinstance(候选,int) and 候选>0:
                return 候选
            if isinstance(候选,float) and 候选>0 and 候选.is_integer():
                return int(候选)
        return None

    @staticmethod
    def 标签(*候选列表:object)->str|None:
        '列表条目上的非空字符串字段，或 None'
        for 候选 in 候选列表:
            if isinstance(候选,str) and len(候选)>0:
                return 候选
        return None

    @staticmethod
    def 列表网址(基址:str)->str:
        '把端点基址与列表路径拼起来。先剥掉全部尾斜杠'
        去尾=基址
        while 去尾.endswith('/'):
            去尾=去尾[:-1]
        return 去尾+'/models'

    @classmethod
    def 有界读取(类,响应:object,网址:str)->str:
        '读回复正文，拒绝超出上限的。响应是 urllib HTTPResponse'
        def 超限()->语言模型错误:
            '超限错误'
            return 语言模型错误(f'{网址} 的回复超过 {回复字节上限} 字节','DISCOVERY_FAILED')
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

    @classmethod
    def 读取列表(类,正文:dict)->list:
        '读一份 OpenAI 兼容列表回复。正文是 JSON 对象 dict'
        if 'data' not in 正文 or not isinstance(正文['data'],list):
            raise 语言模型错误(
                '端点的模型列表没有 data 数组，请手工填写这个提供方的模型',
                'DISCOVERY_FAILED',
            )
        模型列表=[]
        #没有 id 的条目丢掉，不中断整份列表
        for 原始 in 正文['data']:
            if not isinstance(原始,dict):
                continue
            标识=类.标签(原始['id'] if 'id' in 原始 else None)
            if 标识 is None:
                continue
            模型列表.append(发现到的模型(
                标识,
                类.标签(
                    原始['name'] if 'name' in 原始 else None,
                    原始['display_name'] if 'display_name' in 原始 else None,
                ),
                类.容量(
                    原始['context_window'] if 'context_window' in 原始 else None,
                    原始['context_length'] if 'context_length' in 原始 else None,
                ),
                类.容量(
                    原始['max_output_tokens'] if 'max_output_tokens' in 原始 else None,
                    原始['max_tokens'] if 'max_tokens' in 原始 else None,
                ),
            ))
        return 模型列表

    @staticmethod
    def 可用探测密钥(原始:str)->str:
        '接受一把探测密钥，或在头造出之前拒绝它'
        判定=llm.密钥工具.规范化密钥(原始)
        if 判定.通过:
            return 判定.修剪后密钥#通过则返回修剪后的，头里只带这一把
        if 判定.原因=='empty':
            文案='这个提供方的 API 密钥是空的；请在模型页填写，或清空后做未认证探测'
        else:
            文案='这个提供方的 API 密钥含有 HTTP 头无法携带的字符；请只粘贴原始密钥'
        raise 语言模型错误(文案,llm.非法凭证码)

    @staticmethod
    def 已安装模型(提供方:str)->tuple:
        '已安装目录为这条路由通告的模型；目录里没有则空元组'
        结果=[]
        for 模型 in 目录工具.模型(提供方).values():
            结果.append(发现到的模型(
                模型['id'],
                模型['name'],
                模型['contextWindow'],
                模型['maxTokens'],
                tuple(模型['input']),
            ))
        return tuple(结果)

    @classmethod
    def 发现模型(类,请求:dict,已存密钥:可调用|None=None)->list:
        '询问一个草稿提供方端点它所通告的模型。请求为配置面发现 dict'
        提供方=请求['provider'] if 'provider' in 请求 else None
        #点名了路由且目录已有模型，就不再问端点
        if 提供方 is not None:
            已安装=类.已安装模型(提供方)
            if len(已安装)>0:
                return [模型.成字典() for 模型 in 已安装]
        基址=请求['baseURL'] if 'baseURL' in 请求 else None
        if 基址 is None or len(基址)==0:
            路由文案='' if 提供方 is None else 提供方
            raise 语言模型错误(
                f'pi-ai 没有提供方 "{路由文案}" 的目录，模型只能来自端点；请设置 baseURL，或手工填写模型',
                'DISCOVERY_FAILED',
            )
        协议=请求['api'] if 'api' in 请求 else None
        #草稿没写协议时按 Completions 列表问
        if 协议 is None:
            协议='openai-completions'
        if 协议 not in 可询问协议:
            raise 语言模型错误(
                f'协议 "{协议}" 没有本构建能读的模型列表，请手工填写这个提供方的模型',
                'DISCOVERY_UNSUPPORTED',
            )
        网址=类.列表网址(基址)
        供给=请求['apiKey'] if 'apiKey' in 请求 else None
        #草稿没给密钥才回落已存闭包。有供给必须先过规范化
        if 供给 is None and 已存密钥 is not None:
            供给=已存密钥()
        密钥=None if 供给 is None else 类.可用探测密钥(供给)
        请求头映射={'accept':'application/json'}
        if 密钥 is not None:
            请求头映射['authorization']='Bearer '+密钥
        请求头映射.update(llm.归属工具.归属头())
        请求对象=Request(网址,headers=请求头映射,method='GET')
        try:
            响应=urlopen(请求对象)
        except HTTPError as 错误:
            后缀='；请检查 API 密钥' if 错误.code==401 or 错误.code==403 else ''
            raise 语言模型错误(f'{网址} 返回 HTTP {错误.code}{后缀}','DISCOVERY_FAILED')
        except URLError as 错误:
            raise 语言模型错误(f'无法到达 {网址}','DISCOVERY_FAILED',{'cause':错误})
        状态=响应.status
        if 状态<200 or 状态>=300:
            后缀='；请检查 API 密钥' if 状态==401 or 状态==403 else ''
            响应.close()
            raise 语言模型错误(f'{网址} 返回 HTTP {状态}{后缀}','DISCOVERY_FAILED')
        文本=类.有界读取(响应,网址)
        try:
            正文=json.loads(文本)
        except JSONDecodeError as 错误:
            raise 语言模型错误(f'{网址} 的回复不是 JSON','DISCOVERY_FAILED',{'cause':错误})
        if not isinstance(正文,dict):
            raise 语言模型错误(f'{网址} 的回复不是 JSON','DISCOVERY_FAILED')
        return [模型.成字典() for 模型 in 类.读取列表(正文)]
