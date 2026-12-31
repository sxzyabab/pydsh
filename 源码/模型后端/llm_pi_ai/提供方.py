'构造一条已配置路由注册进适配器 Models 集合的 pi-ai Provider'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import pi_ai#外部依赖胶水（pi-ai SDK）
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 目录错误
lazy from .目录 import 目录工具
lazy from .模型 import 模型工具

@数据类(frozen=True)
class 密钥解析:
    '一次密钥解析。交给派爱时组回 auth 与 source'
    认证头:tuple
    来源:str

    def 成字典(自身)->dict:
        '派爱按 auth 与 source 读这次解析'
        return {'auth':dict(自身.认证头),'source':自身.来源}

@数据类(frozen=True)
class 路由规格:
    '构建派爱提供方前的路由规格。协议与基址缺席为 None'
    提供方:str
    展示名:str
    模型:tuple
    点名凭证:bool
    协议:object=None
    基址:object=None

__all__=('派提供方工具','密钥解析','路由规格')#仅中文公开名

class 派提供方工具:
    '把一条已解析路由构造成派爱提供方，并按协议名取线路实现'
    协议表=None#按协议名取 ProviderStreams 的工厂表，模块末尾建好

    @staticmethod
    def 协议工厂(协议名:str)->可调用:
        '调用时按 api 名取 ProviderStreams'
        def 工厂()->object:
            return pi_ai.get_api_provider(协议名)
        return 工厂

    @classmethod
    def 协议表建(类)->dict:
        'Python pi-py-ai 无 api/*.lazy；用 get_api_provider 充当 createProvider 用的协议实现'
        return {
            'openai-completions':类.协议工厂('openai-completions'),
            'openai-responses':类.协议工厂('openai-responses'),
            'anthropic-messages':类.协议工厂('anthropic-messages'),
        }

    @classmethod
    def 受支持协议(类)->list:
        '已配置路由可以点名的每条线路协议，按到达次数从多到少'
        return list(类.协议表.keys())

    @staticmethod
    def 线束密钥认证(名称:str)->dict:
        '给 harness 自己认证的路由用的 api-key 认证'
        def 解析(选项:dict)->dict:
            '按次解析密钥覆盖。选项是流式调用 dict'
            if 'credential' not in 选项:
                解析结果=密钥解析((),名称)
            else:
                凭证=选项['credential']
                #显式空凭证或没有 key，这次就不附加 api-key
                if 凭证 is None or 'key' not in 凭证:
                    解析结果=密钥解析((),名称)
                else:
                    密钥=凭证['key']
                    认证头=() if 密钥 is None else (('apiKey',密钥),)
                    解析结果=密钥解析(认证头,名称)
            return 解析结果.成字典()
        return {'name':名称,'resolve':解析}

    @classmethod
    def 路由认证(类,规格:路由规格,目录:object)->object:
        '一条路由解析其凭证所经的认证。规格为路由规格；目录为 SDK 提供方对象或 None'
        if 目录 is None:
            return {'apiKey':类.线束密钥认证(规格.展示名)}
        目录认证=目录.auth
        if 目录认证 is None:
            return {'apiKey':类.线束密钥认证(规格.展示名)}
        密钥方法=目录认证.apiKey
        #已有密钥方法，或不点名凭证，都保留目录认证，避免盖掉 OAuth
        if 密钥方法 is not None or not 规格.点名凭证:
            return 目录认证
        合并=dict(vars(目录认证))
        合并['apiKey']=类.线束密钥认证(规格.展示名)
        return 合并

    @classmethod
    def 复用目录提供方(类,目录基:object,规格:路由规格)->dict:
        '用本路由的模型与身份复用已安装目录提供方。目录基为 SDK 对象，规格为路由规格'
        if 规格.基址 is not None:
            基址=规格.基址
        else:
            基址=目录基.baseUrl

        def 取模型()->list:
            return list(规格.模型)

        def 目录流(模型:object,上下文:object,选项:object)->object:
            return 目录基.stream(模型,上下文,选项)

        def 简化流(模型:object,上下文:object,选项:object)->object:
            return 目录基.stream_simple(模型,上下文,选项)
        提供方={
            'id':规格.提供方,
            'name':规格.展示名,
            'auth':类.路由认证(规格,目录基),
            'getModels':取模型,
            'stream':目录流,
            'streamSimple':简化流,
        }
        #有端点才写 baseUrl。缺席则沿用目录提供方自己的端点
        if 基址 is not None:
            提供方['baseUrl']=基址
        return 提供方

    @classmethod
    def 构建(类,规格:路由规格)->object:
        '为一条已解析路由构建 pi-ai 提供方。规格为路由规格'
        目录=目录工具.提供方(规格.提供方)
        #已运来且没改协议，复用目录流，避免换一套线路
        if 目录 is not None and 规格.协议 is None:
            return 类.复用目录提供方(目录,规格)
        if 规格.协议 is None:
            协议实现=None
        elif 规格.协议 not in 类.协议表:
            协议实现=None
        else:
            协议实现=类.协议表[规格.协议]()
        if 协议实现 is None:
            raise 目录错误(
                f'llm-pi-ai: 提供方 "{规格.提供方}" 点名的协议 "{规格.协议}" 本构建无法服务；'
                f'可服务的协议有 {", ".join(类.受支持协议())}',
            )
        构造={
            'id':规格.提供方,
            'name':规格.展示名,
            'auth':类.路由认证(规格,目录),
            'models':list(规格.模型),
            'api':协议实现,
        }
        #缺席端点不写进构造，让 createProvider 用协议默认
        if 规格.基址 is not None:
            构造['baseUrl']=规格.基址
        return 模型工具.创建提供方(构造)

派提供方工具.协议表=派提供方工具.协议表建()#与旧实现一样在导入期建表，缺协议当场暴露
