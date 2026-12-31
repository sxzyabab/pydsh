'一条提供方路由的模型目录物化'
from __future__ import annotations
lazy import pi_ai#外部依赖胶水（pi-ai SDK）
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 目录错误
lazy from ...基础设施.通用工具 import 是否整值数
if 仅类型检查:
    from .配置 import 路由表

@数据类(frozen=True)
class 物化目录:
    '一条路由物化后的可服务模型、显式按次上限、档位与按模型诊断'
    模型:tuple
    配置上限:tuple
    模型错误:tuple
    档位表:tuple=()

@数据类(frozen=True)
class 目录路由请求:
    '解析一条路由目录时的路由级输入。模型条目与覆盖仍是配置字典'
    提供方:str
    默认输入:tuple
    默认上下文窗口:object
    默认最大输出:object
    协议:object=None
    基址:object=None
    模型:object=None
    模型覆盖:object=None
    兼容:object=None

__all__=(#仅中文公开名
    '无费用','模态列表','思考档位列表','受支持思考格式',
    '目录工具','物化目录','目录路由请求',
)

无费用={'input':0,'output':0,'cacheRead':0,'cacheWrite':0}

模态门={
    'text':True,
    'image':True,
}#键集合挡住目录里没见过的模态
模态列表=tuple(模态门.keys())

思考档位门={
    'off':True,
    'minimal':True,
    'low':True,
    'medium':True,
    'high':True,
    'xhigh':True,
    'max':True,
}#键集合挡住目录里没见过的档位
思考档位列表=tuple(思考档位门.keys())

思考格式门={
    'openai':True,
    'deepseek':True,
    'openrouter':True,
    'together':True,
    'zai':True,
    'qwen':True,
    'string-thinking':True,
    'ant-ling':True,
}#键集合挡住目录里没见过的思考格式
受支持思考格式=tuple(思考格式门.keys())

class 目录工具:
    'pi-ai 已安装目录与配置条目的合并：回答一条路由能服务哪些模型，并给出注册与目录事实'
    提供方索引=None#第一次向 pi-ai 要内置提供方后复用

    @staticmethod
    def 路由键(路由项:dict)->str:
        '取出可比较事实上的路由键'
        return 路由项['provider']

    @classmethod
    def 登记事实(类,配置表:路由表)->list:
        '注册表按路由捕获这些；这里的变更必须重新注册'
        条目=[]
        for 路由 in 配置表.路由:
            条目.append({
                'provider':路由.提供方,
                'displayName':路由.展示名,
                'retryPolicy':路由.重试政策,
            })
        条目.sort(key=类.路由键)
        return 条目

    @classmethod
    def 目录条目(类,配置表:路由表,设置空间:str)->list:
        '可配置提供方目录：能认证的已安装目录路由，加上当前配置声明的每条路由'
        目录路由=list(类.标识列表())
        目录集合=set(目录路由)
        条目表={}

        def 声明(提供方:str,展示名:str,错误:object=None):
            条目={'provider':提供方,'displayName':展示名,'settingsNs':设置空间,'settingsPath':['providers',提供方],'declared':提供方 not in 目录集合}
            if 错误 is not None:
                条目['error']=错误
            条目表[提供方]=条目
        #只有声明了密钥方法的目录路由才广告。仅 OAuth 的不出现
        for 提供方 in 目录路由:
            if 类.接受密钥(提供方):
                声明(提供方,提供方)
        for 路由 in 配置表.路由:
            声明(路由.提供方,路由.展示名,路由.目录错误)
        return list(条目表.values())

    @staticmethod
    def 非法(提供方:str,细节:str):
        '带路由诊断抛出目录错误'
        raise 目录错误(f'llm-pi-ai: provider "{提供方}" {细节}')

    @staticmethod
    def 已声明输入(已配置:object)->list|None:
        '条目声明的模态，空或缺席则无答案。交给派爱的模型描述要列表'
        if 已配置 is None or len(已配置)==0:
            return None
        return list(已配置)

    @classmethod
    def 提供方表(类)->dict:
        '已安装目录提供方按 id 构造一次。同 id 后出现的覆盖先出现的'
        if 类.提供方索引 is None:
            索引={}
            for 提供方 in pi_ai.builtinProviders():
                索引[提供方.id]=提供方
            类.提供方索引=索引
        return 类.提供方索引

    @classmethod
    def 提供方(类,提供方:str)->object:
        '按路由取目录提供方，未运来则为 None'
        索引=类.提供方表()
        if 提供方 not in 索引:
            return None
        return 索引[提供方]

    @staticmethod
    def 标识列表()->object:
        '已安装 pi-ai 目录运来的每条提供方路由'
        return pi_ai.getBuiltinProviders()

    @classmethod
    def 接受密钥(类,提供方:str)->bool:
        '目录提供方是否声明 api-key 方法'
        条目=类.提供方(提供方)
        if 条目 is None:
            return False
        认证=条目.auth
        if 认证 is None:
            return False
        return 认证.apiKey is not None

    @staticmethod
    def 模型作字典(模型:object)->dict:
        '把目录模型收成字典以便展开覆盖'
        if 模型 is None:
            return {}
        return dict(vars(模型))

    @classmethod
    def 模型(类,提供方:str)->dict:
        '一条路由的已安装目录模型，按模型 id 索引。同 id 后出现的覆盖先出现的'
        if 提供方 not in 类.提供方表():
            return {}
        按标识索引={}
        for 模型 in pi_ai.getBuiltinModels(提供方):
            字典=类.模型作字典(模型)
            按标识索引[字典['id']]=字典
        return 按标识索引

    @staticmethod
    def 共用协议(默认表:dict)->str|None:
        '一条目录路由已运来模型所同意的那一条线路协议。空目录或多种协议则没有共用答案'
        协议集合=set()
        for 模型 in 默认表.values():
            协议集合.add(模型['api'])
        if len(协议集合)==1:
            return next(iter(协议集合))
        return None

    @classmethod
    def 解析推理(类,提供方:str,条目:dict,目录基:dict|None)->dict:
        '从已声明力度解析一个模型的推理能力'
        #没写力度就继承目录。显式 false 才关掉，和省略不同
        if 'reasoningEfforts' not in 条目:
            if 目录基 is None:
                基推理=False
            elif 'reasoning' in 目录基:
                基推理=目录基['reasoning']
            else:
                基推理=False
            return {'reasoning':基推理}
        力度=条目['reasoningEfforts']
        if 力度 is False:
            return {'reasoning':False}
        #空映射不合法。除了 off 没有思考档，也应写成 false
        if 力度 is None or (isinstance(力度,dict) and len(力度)==0):
            类.非法(提供方,f'模型 "{条目["id"]}" 的 reasoningEfforts 是空的；请写明档位，非推理模型写成 false，或省略该字段以沿用目录')
        已声明=[]
        for 档位 in 思考档位列表:
            if 档位 not in 力度:
                continue
            已声明.append((档位,力度[档位]))
        for 档位,线路 in 已声明:
            if 线路 is None:
                if 档位!='off':
                    类.非法(提供方,f'模型 "{条目["id"]}" 的 reasoningEfforts.{档位} 必须给出要发送的线路值；只有 off 可以留空')
            elif len(线路)==0:
                类.非法(提供方,f'模型 "{条目["id"]}" 的 reasoningEfforts.{档位} 不能是空字符串')
        仅关闭=True
        for 档位,线路 in 已声明:
            if 档位!='off':
                仅关闭=False
                break
        if 仅关闭:
            类.非法(提供方,f'模型 "{条目["id"]}" 的 reasoningEfforts 除了 off 没有别的档位；请声明思考档，或把非推理模型写成 false')
        #没点名的已知档位钉成不支持，避免留下目录残留
        映射={}
        for 档位 in 思考档位列表:
            if 档位 not in 力度:
                映射[档位]=None
            elif 力度[档位] is not None:
                映射[档位]=力度[档位]
        return {'reasoning':True,'thinkingLevelMap':映射}

    @classmethod
    def 解析兼容(类,提供方:str,条目:dict,路由:object,目录基:dict|None,协议:object)->dict:
        '从配置的推理开关解析一个模型的 compat 块'
        if 'compat' in 条目 and 条目['compat'] is not None:
            条目兼容=条目['compat']
        else:
            条目兼容={}
        if 路由 is None:
            路由兼容={}
        else:
            路由兼容=路由
        思考格式=条目兼容['thinkingFormat'] if 'thinkingFormat' in 条目兼容 else None
        if 思考格式 is None:
            思考格式=路由兼容['thinkingFormat'] if 'thinkingFormat' in 路由兼容 else None
        支持力度=条目兼容['supportsReasoningEffort'] if 'supportsReasoningEffort' in 条目兼容 else None
        if 支持力度 is None:
            支持力度=路由兼容['supportsReasoningEffort'] if 'supportsReasoningEffort' in 路由兼容 else None
        if 思考格式 is None and 支持力度 is None:
            return {}
        #这两条开关只存在于 Completions。模型自己写了却不是该协议就拒绝
        if 协议!='openai-completions':
            模型开了格式='compat' in 条目 and 条目['compat'] is not None and 'thinkingFormat' in 条目['compat']
            模型开了力度='compat' in 条目 and 条目['compat'] is not None and 'supportsReasoningEffort' in 条目['compat']
            if 模型开了格式 or 模型开了力度:
                类.非法(提供方,f'模型 "{条目["id"]}" 写了推理兼容开关，但它的协议是 "{协议}"；thinkingFormat 与 supportsReasoningEffort 只存在于 openai-completions')
            return {}
        #只继承同协议目录基的 compat，再让配置开关盖上去
        可继承=None
        if 目录基 is not None and 'api' in 目录基 and 目录基['api']==协议:
            可继承=目录基['compat'] if 'compat' in 目录基 else None
        兼容={}
        if 可继承 is not None:
            兼容.update(可继承)
        if 思考格式 is not None:
            兼容['thinkingFormat']=思考格式
        if 支持力度 is not None:
            兼容['supportsReasoningEffort']=支持力度
        return {'compat':兼容}

    @classmethod
    def 解析路由模型(类,请求:目录路由请求,校验:str='strict')->物化目录:
        '在已配置条目下合并已安装目录默认，物化一条路由的目录。请求为目录路由请求；校验为 strict 或 deferred'
        提供方=请求.提供方
        默认表=类.模型(提供方)
        目录方=类.提供方(提供方)
        提供方基址=None if 目录方 is None else 目录方.baseUrl
        #空列表是整份替换成空，不能用 or 回落到目录
        if 请求.模型 is not None:
            已配置=请求.模型
        else:
            已配置=[]
        if 请求.模型覆盖 is not None:
            覆盖=请求.模型覆盖
        else:
            覆盖={}
        模型错误=[]
        for 标识,一条 in 覆盖.items():
            if len(标识)==0:
                类.非法(提供方,'modelOverrides 有一条空的模型标识')
            if len(默认表)==0:
                类.非法(提供方,f'为 "{标识}" 写了 modelOverrides，但已安装目录没有这条路由；手写路由必须在 models 里逐条列出模型')
            if len(已配置)>0:
                类.非法(提供方,f'在 models 列表旁边又为 "{标识}" 写了 modelOverrides；models 已经替换目录，字段请写在条目上')
            if 标识 not in 默认表:
                消息=f'modelOverrides 点了目录里没有的 "{标识}"'
                if 校验=='strict':
                    类.非法(提供方,消息)
                模型错误.append((标识,'llm-pi-ai: provider "'+提供方+'" '+消息))
            if 'id' in 一条:
                类.非法(提供方,f'modelOverrides 条目 "{标识}" 又写了 id，标识就是字典键')
        if len(已配置)>0:
            条目列表=list(已配置)
        else:
            条目列表=[]
            for 模型 in 默认表.values():
                一条={'id':模型['id']}
                if 模型['id'] in 覆盖 and 覆盖[模型['id']] is not None:
                    一条.update(覆盖[模型['id']])
                条目列表.append(一条)
        if len(条目列表)==0:
            类.非法(提供方,'没有解析出任何模型；已安装目录没有这条路由，必须在配置里列出 models')
        路由协议=类.共用协议(默认表)
        if 请求.兼容 is not None:
            路由兼容=请求.兼容
        else:
            路由兼容={}
        路由开了兼容=('thinkingFormat' in 路由兼容) or ('supportsReasoningEffort' in 路由兼容)
        见过的标识=set()
        配置上限=[]
        档位表=[]
        模型列表=[]
        for 条目 in 条目列表:
            try:
                物化=类.物化一条(提供方,条目,默认表,提供方基址,请求,路由协议,路由兼容,见过的标识,配置上限)
                模型列表.append(物化)
                档位={}
                if 物化.get('intelligence') is not None:
                    档位['intelligence']=物化['intelligence']
                if 物化.get('priceTier') is not None:
                    档位['priceTier']=物化['priceTier']
                if len(档位)>0:
                    档位表.append((物化['id'],档位))
            except 目录错误 as 错误:
                if 校验=='strict':
                    raise 错误
                模型错误.append((条目['id'],str(错误)))
                continue
        错误标识=set(标识 for 标识,诊断 in 模型错误)
        可服务=[模型 for 模型 in 模型列表 if 模型['id'] not in 错误标识]
        有补全=False
        for 模型 in 可服务:
            if 模型['api']=='openai-completions':
                有补全=True
                break
        #路由级思考开关必须落在 openai-completions 上
        if 路由开了兼容 and not 有补全:
            类.非法(提供方,'写了推理兼容开关，但这条路由上没有 openai-completions 模型；thinkingFormat 与 supportsReasoningEffort 只存在于该协议')
        return 物化目录(tuple(可服务),tuple(配置上限),tuple(模型错误),tuple(档位表))

    @staticmethod
    def 价位档(费用:dict)->str|None:
        '目录给出的每 token 费用折成低中高档。全零表示目录没给价格，不是免费'
        输入费=费用['input'] if 'input' in 费用 else 0
        输出费=费用['output'] if 'output' in 费用 else 0
        if (not isinstance(输入费,(int,float))) or (not isinstance(输出费,(int,float))):
            return None
        合计=输入费+输出费
        if 合计<=0:
            return None
        #阈值按每百万 token 美元计：2 以下算低，10 以下算中，其余为高
        if 合计<2/1000000:
            return '低'
        if 合计<10/1000000:
            return '中'
        return '高'

    @classmethod
    def 物化一条(类,提供方:str,条目:dict,默认表:dict,提供方基址:object,请求:目录路由请求,路由协议:object,路由兼容:dict,见过的标识:set,配置上限:list)->dict:
        '把一条模型条目合并成派爱可服务的模型描述'
        if len(条目['id'])==0:
            类.非法(提供方,'有一条模型的标识是空的')
        if 条目['id'] in 见过的标识:
            类.非法(提供方,f'模型 "{条目["id"]}" 列了不止一次')
        见过的标识.add(条目['id'])
        目录基=默认表[条目['id']] if 条目['id'] in 默认表 else None
        #协议、端点、窗口和上限都是条目，再目录，再路由默认
        协议=请求.协议
        if 协议 is None and 目录基 is not None and 'api' in 目录基:
            协议=目录基['api']
        if 协议 is None:
            协议=路由协议
        if 协议 is None:
            类.非法(提供方,f'模型 "{条目["id"]}" 需要 api；目录没有它，请把路由的 api 设成端点实际使用的协议')
        基址=请求.基址
        if 基址 is None and 目录基 is not None and 'baseUrl' in 目录基:
            基址=目录基['baseUrl']
        if 基址 is None:
            基址=提供方基址
        if 基址 is None:
            类.非法(提供方,f'模型 "{条目["id"]}" 需要 baseURL；已安装目录没有这条路由')
        窗口=条目['contextWindow'] if 'contextWindow' in 条目 else None
        if 窗口 is None and 目录基 is not None and 'contextWindow' in 目录基:
            窗口=目录基['contextWindow']
        if 窗口 is None:
            窗口=请求.默认上下文窗口
        if not 是否整值数(窗口) or 窗口<=0:
            类.非法(提供方,f'模型 "{条目["id"]}" 的 contextWindow 必须是正整数')
        上限=条目['maxTokens'] if 'maxTokens' in 条目 else None
        if 上限 is None and 目录基 is not None and 'maxTokens' in 目录基:
            上限=目录基['maxTokens']
        if 上限 is None:
            上限=请求.默认最大输出
        if not 是否整值数(上限) or 上限<=0:
            类.非法(提供方,f'模型 "{条目["id"]}" 的 maxTokens 必须是正整数')
        #只有条目自己写了 maxTokens 才记入按次上限，目录继承的不进
        if 'maxTokens' in 条目 and 条目['maxTokens'] is not None:
            配置上限.append((条目['id'],条目['maxTokens']))
        物化=dict(目录基) if 目录基 is not None else {}
        物化['id']=条目['id']
        名称=条目['name'] if 'name' in 条目 else None
        if 名称 is None and 目录基 is not None and 'name' in 目录基:
            名称=目录基['name']
        if 名称 is None:
            名称=条目['id']
        物化['name']=名称
        物化['api']=协议
        物化['provider']=提供方
        物化['baseUrl']=基址
        输入=类.已声明输入(条目['input'] if 'input' in 条目 else None)
        if 输入 is None and 目录基 is not None and 'input' in 目录基:
            输入=目录基['input']
        if 输入 is None:
            输入=list(请求.默认输入)
        物化['input']=输入
        if 目录基 is None or 'cost' not in 目录基:
            费用=None
        else:
            费用=目录基['cost']
        物化['cost']=无费用 if 费用 is None else 费用
        物化['priceTier']=类.价位档(物化['cost'])
        #条目显式写了档位就盖过目录推断
        if 条目.get('intelligence') is not None:
            物化['intelligence']=条目['intelligence']
        if 条目.get('priceTier') is not None:
            物化['priceTier']=条目['priceTier']
        物化['contextWindow']=窗口
        物化['maxTokens']=上限
        物化.update(类.解析推理(提供方,条目,目录基))
        物化.update(类.解析兼容(提供方,条目,路由兼容,目录基,协议))
        return 物化
