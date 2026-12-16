'构造一条已配置路由注册进适配器 Models 集合的 pi-ai Provider'
import pi_ai#外部依赖胶水（pi-ai SDK）
from dataclasses import dataclass as 数据类
from .异常 import 目录错误

@数据类(frozen=True)
class 密钥解析:
    '一次密钥解析。交给派爱时组回 auth 与 source'
    认证头:dict
    来源:str

@数据类(frozen=True)
class 路由规格:
    '构建派爱提供方前的路由规格。协议与基址缺席为 None'
    提供方:str
    展示名:str
    模型:list
    点名凭证:bool
    协议:object=None
    基址:object=None
from .目录 import 目录提供方
from .模型 import 创建提供方

__all__=('受支持协议','线束密钥认证','路由认证','复用目录提供方','构建提供方')#仅中文公开名

def 协议工厂(协议名):
    '调用时按 api 名取 ProviderStreams'
    def 工厂():
        return pi_ai.get_api_provider(协议名)
    return 工厂

# Python pi-py-ai 无 api/*.lazy；用 get_api_provider 充当 createProvider 用的协议实现。
协议表={
    'openai-completions':协议工厂('openai-completions'),
    'openai-responses':协议工厂('openai-responses'),
    'anthropic-messages':协议工厂('anthropic-messages'),
}

def 受支持协议():
    '已配置路由可以点名的每条线路协议，按到达次数从多到少'
    return list(协议表.keys())

def 线束密钥认证(名称):
    '给 harness 自己认证的路由用的 api-key 认证'
    def 解析(选项):
        '按次解析密钥覆盖。选项是流式调用 dict'
        if 'credential' not in 选项:
            解析结果=密钥解析({},名称)
        else:
            凭证=选项['credential']
            #显式空凭证或没有 key，这次就不附加 api-key
            if 凭证 is None or 'key' not in 凭证:
                解析结果=密钥解析({},名称)
            else:
                密钥=凭证['key']
                认证头={} if 密钥 is None else {'apiKey':密钥}
                解析结果=密钥解析(认证头,名称)
        return {'auth':解析结果.认证头,'source':解析结果.来源}
    return {'name':名称,'resolve':解析}

def 路由认证(规格,目录):
    '一条路由解析其凭证所经的认证。规格为路由规格；目录为 SDK 提供方对象或 None'
    if 目录 is None:
        return {'apiKey':线束密钥认证(规格.展示名)}
    目录认证=目录.auth
    if 目录认证 is None:
        return {'apiKey':线束密钥认证(规格.展示名)}
    密钥方法=目录认证.apiKey
    #已有密钥方法，或不点名凭证，都保留目录认证，避免盖掉 OAuth
    if 密钥方法 is not None or not 规格.点名凭证:
        return 目录认证
    合并=dict(vars(目录认证))
    合并['apiKey']=线束密钥认证(规格.展示名)
    return 合并

def 复用目录提供方(目录基,规格):
    '用本路由的模型与身份复用已安装目录提供方。目录基为 SDK 对象，规格为路由规格'
    if 规格.基址 is not None:
        基址=规格.基址
    else:
        基址=目录基.baseUrl
    def 取模型():
        return 规格.模型
    def 目录流(模型,上下文,选项):
        return 目录基.stream(模型,上下文,选项)
    def 简化流(模型,上下文,选项):
        return 目录基.stream_simple(模型,上下文,选项)
    提供方={
        'id':规格.提供方,
        'name':规格.展示名,
        'auth':路由认证(规格,目录基),
        'getModels':取模型,
        'stream':目录流,
        'streamSimple':简化流,
    }
    #有端点才写 baseUrl。缺席则沿用目录提供方自己的端点
    if 基址 is not None:
        提供方['baseUrl']=基址
    return 提供方

def 构建提供方(规格):
    '为一条已解析路由构建 pi-ai 提供方。规格为路由规格'
    目录=目录提供方(规格.提供方)
    #已运来且没改协议，复用目录流，避免换一套线路
    if 目录 is not None and 规格.协议 is None:
        return 复用目录提供方(目录,规格)
    if 规格.协议 is None:
        工厂=None
    elif 规格.协议 not in 协议表:
        工厂=None
    else:
        工厂=协议表[规格.协议]
    协议名=规格.协议
    协议实现=None
    if 工厂 is not None:
        try:
            协议实现=工厂()
        except KeyError:
            协议实现=None
    if 协议实现 is None:
        raise 目录错误(
            f'llm-pi-ai: 提供方 "{规格.提供方}" 点名的协议 "{协议名}" 本构建无法服务；'
            f'可服务的协议有 {", ".join(受支持协议())}',
        )
    构造={
        'id':规格.提供方,
        'name':规格.展示名,
        'auth':路由认证(规格,目录),
        'models':规格.模型,
        'api':协议实现,
    }
    #缺席端点不写进构造，让 createProvider 用协议默认
    if 规格.基址 is not None:
        构造['baseUrl']=规格.基址
    return 创建提供方(构造)
