'Search 与 Fetch API 共用的鉴权和拒绝重定向的传输'
from __future__ import annotations
lazy import json
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from json import JSONDecodeError as JSON解码错误
lazy from requests import Session as 会话
lazy from requests import RequestException as 请求异常
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...凭据.凭据 import 凭证工具
lazy from ...工具.启动环境 import 启动环境工具
lazy from ..web import 网络错误,提供方失败,缺少凭据
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '深度求索网页认证','凭据就绪','网页传输工具',
]

账号提供方='deepseek-account'
用户代理='deepseek-harness/0.0.1'


class 网页传输工具:
    'Search 与 Fetch 共用的记录判定、凭据来源、错误投影与派发'
    @staticmethod
    def 是记录(输入值:object)->bool:
        '可读的 JSON 对象。数组不算'
        return isinstance(输入值,dict)

    @staticmethod
    def 无效响应()->提供方失败:
        '上游 JSON 不合约定。不把响应正文写进错误'
        return 提供方失败('DeepSeek 返回了无法解析的响应正文')

    @staticmethod
    def 有深度求索网页凭据(认证:dict)->bool:
        '只看有没有来源，不解析密钥'
        字面量=认证.get('apiKey')
        字面长度=len(字面量) if isinstance(字面量,str) else 0
        return 字面长度>0 or 认证.get('resolveApiKey') is not None or 认证.get('resolveAccountToken') is not None

    @staticmethod
    def 端点错误(指引:dict,端点:str,消息:str,原因:object=None)->提供方失败:
        '派发开始之后的失败带上端点和设置位置'
        正文=(
            消息+'\n\n这次网页请求使用的端点是 '+紧凑json编码(端点)+'。'
            +指引['subject']+' 的端点配置与聊天分开。如果该端点并非本意，'
            +'引导用户打开插件 > 内置插件设置 > '+指引['page']+'，在那里可以'
            +'修改并保存 '+指引['label']+'。如果该设置页不可用，用户可以设置 '
            +指引['plugin']+'.'+指引['field']+' 为受信任的 DeepSeek 端点。只有用户应选择或更改端点。'
        )
        if 原因 is None:
            return 提供方失败(正文)
        return 提供方失败(正文,原因)

    @staticmethod
    def 解析凭据(解析:可调用)->object:
        '解析失败记成提供方错误'
        try:
            return 解析()
        except 网络错误:
            raise
        except Exception as 错误:
            raise 提供方失败('DeepSeek 网页凭据解析失败：'+str(错误),错误)

    @staticmethod
    def 派发深度求索网页(选项:dict,请求:dict)->object:
        '用同一份设置和凭据派发一次。重定向不跟随'
        端点=请求['endpoint']
        认证=认证头(选项,请求)
        #发出前定好头和 JSON 正文
        记录=请求.get('recordRequest')
        if 记录 is not None:
            记录(端点)
        请求头=dict(认证['headers'])
        if isinstance(请求.get('headers'),dict):
            请求头.update(请求['headers'])
        请求头['content-type']='application/json'
        请求头['accept']='application/json'
        请求头['user-agent']=用户代理
        载荷=紧凑json编码(请求['body']).encode('utf-8')
        连接=会话()
        响应=None
        try:
            try:
                响应=连接.post(端点,data=载荷,headers=请求头,allow_redirects=False)
            except 网络错误:
                raise
            except 请求异常 as 错误:
                raise 网页传输工具.端点错误(请求['guidance'],端点,'DeepSeek 网页请求失败：'+str(错误),错误)
            状态=响应.status_code
            if 状态<200 or 状态>=300:
                消息='DeepSeek API 错误（HTTP '+str(状态)+'）'
                try:
                    消息=消息+读取错误详情(响应.text)
                except 网络错误:
                    raise
                except JSON解码错误:
                    消息=消息#详情不是 JSON 时保留只有状态码的消息
                if 状态==401 and 认证['kind']=='account':
                    raise 账号被拒(消息)
                raise 网页传输工具.端点错误(请求['guidance'],端点,消息)
            #2xx 的 JSON 交给请求里的 decode
            try:
                载荷值=json.loads(响应.text)
                return 请求['decode'](载荷值)
            except 网络错误:
                raise
            except Exception as 错误:
                if isinstance(错误,网络错误):
                    消息=错误.args[0] if len(错误.args)>0 else str(错误)
                else:
                    消息='DeepSeek 返回了无法处理的响应正文：'+str(错误)
                raise 网页传输工具.端点错误(请求['guidance'],端点,消息,错误)
        finally:
            if 响应 is not None:
                响应.close()
            连接.close()



def 深度求索网页认证(上下文:上下文,配置:dict)->dict:
    '为一次操作解析凭据来源，不把密钥留在提供方上'
    密钥环境=凭证工具.凭证引用(配置['apiKeyEnv'])
    字面量=配置.get('apiKey')
    字面量密钥=字面量 if isinstance(字面量,str) and len(字面量)>0 else None

    #账号令牌和 API 密钥都留到调用时再解析
    def 解析账号令牌(端点:str)->object:
        '账号路由才向账号服务要这一端点的令牌'
        智能体=上下文.获取服务('agents')
        发起方=None if 智能体 is None else 智能体.当前发起方()
        会话=None if 发起方 is None else 发起方.session
        请求上下文=None if 会话 is None else 会话.请求上下文()
        提供方=None if 请求上下文 is None else 请求上下文.get('provider')
        if 提供方!=账号提供方:
            return None
        账号=上下文.获取服务('deepseekAccount')
        if 账号 is None:
            return None
        return 账号.解析令牌(端点)

    def 解析密钥()->str|None:
        '有凭证服务就走凭证。否则环境就是整个凭证平面'
        凭证=上下文.获取服务('credentials')
        if 凭证 is not None:
            命中=凭证.解析(密钥环境)
            if 命中 is None:
                return None
            return 命中.解析值
        环境项=启动环境工具.取启动环境(上下文)[密钥环境]
        if 环境项 is not None and isinstance(环境项.get('value'),str) and len(环境项['value'])>0:
            return 环境项['value']
        return None

    认证={'resolveAccountToken':解析账号令牌,'resolveApiKey':解析密钥,'apiKeyEnv':密钥环境}
    if 字面量密钥 is not None:
        认证['apiKey']=字面量密钥
    return 认证


def 凭据就绪(上下文:上下文,配置:dict,路由:object)->bool:
    '账号令牌优先，然后才是字面密钥或已配置的引用。读失败回答假'
    if 路由==账号提供方:
        账号=上下文.获取服务('deepseekAccount')
        if 账号 is not None:
            try:
                令牌=账号.解析令牌(配置['baseURL'])
            except Exception as 读不到授予:
                读不到授予=None
                return False
            if isinstance(令牌,str) and len(令牌)>0:
                return True
    字面量=配置.get('apiKey')
    if isinstance(字面量,str) and len(字面量)>0:
        return True
    密钥环境=凭证工具.凭证引用(配置['apiKeyEnv'])
    凭证=上下文.获取服务('credentials')
    if 凭证 is None:
        环境项=启动环境工具.取启动环境(上下文)[密钥环境]
        return 环境项 is not None and isinstance(环境项.get('value'),str) and len(环境项['value'])>0
    try:
        return 凭证.描述(密钥环境).已配置 is True
    except Exception as 读不到存储:
        读不到存储=None
        return False


def 账号被拒(消息:str)->提供方失败:
    '账号令牌被拒时，指引重新登录，而不是改端点'
    return 提供方失败(
        消息+'\n\nDeepSeek 拒绝了这次网页请求使用的账号登录。'
        +'引导用户重新登录 DeepSeek；端点不必修改。',
    )


def 解析接口密钥(选项:dict,插件:str)->str:
    '解析这一次的 API 密钥，不留在提供方上'
    字面量=选项.get('apiKey')
    if isinstance(字面量,str) and len(字面量)>0:
        return 字面量
    解析=选项.get('resolveApiKey')
    解析出的密钥=None if 解析 is None else 网页传输工具.解析凭据(解析)
    if isinstance(解析出的密钥,str) and len(解析出的密钥)>0:
        return 解析出的密钥
    引用=选项.get('apiKeyEnv')
    if 引用 is None:
        引用='DEEPSEEK_API_KEY'
    raise 缺少凭据(
        'DeepSeek 网页访问没有 "'+str(引用)+'" 的 API 密钥；请通过凭据服务存放'
        +'（网页的模型页会写入它），或在启动环境里导出，或在 '+插件+' 配置里设置字面量'
        +' "apiKey"；使用 DeepSeek 账号模型的对话'
        +'会改用账号登录来搜索',
    )


def 认证头(选项:dict,请求:dict)->dict:
    '有账号令牌就只用它。否则用 API 密钥'
    解析账号=选项.get('resolveAccountToken')

    def 取账号令牌()->object:
        '按这次请求的端点向账号服务要令牌'
        return 解析账号(请求['endpoint'])

    令牌=None if 解析账号 is None else 网页传输工具.解析凭据(取账号令牌)
    if isinstance(令牌,str) and len(令牌)>0:
        return {'kind':'account','headers':{'x-dsh-auth-token':令牌}}
    密钥=解析接口密钥(选项,请求['guidance']['plugin'])
    请求头={'authorization':'Bearer '+密钥}
    附加=请求.get('apiKeyHeaders')
    if 附加 is not None:
        请求头.update(附加(密钥))
    return {'kind':'api-key','headers':请求头}


def 读取错误详情(原文:str)->str:
    '从错误 JSON 里取出说明。没有就返回空'
    解析=json.loads(原文)
    if not 网页传输工具.是记录(解析):
        return ''
    错误字段=解析.get('error')
    if isinstance(错误字段,str):
        详情=错误字段
    elif 网页传输工具.是记录(错误字段):
        详情=错误字段.get('message')
    else:
        详情=解析.get('message')
    if isinstance(详情,str) and len(详情)>0:
        return ': '+详情
    return ''
