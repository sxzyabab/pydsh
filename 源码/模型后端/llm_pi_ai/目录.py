'一条提供方路由的模型目录物化'
import pi_ai#外部依赖胶水（pi-ai SDK）
from dataclasses import dataclass as 数据类
from .异常 import 配置错误,目录错误

@数据类(frozen=True)
class 物化目录:
    '一条路由物化后的可服务模型、显式按次上限与按模型诊断'
    模型:list
    配置上限:dict
    模型错误:dict

@数据类(frozen=True)
class 目录路由请求:
    '解析一条路由目录时的路由级输入。模型条目与覆盖仍是配置字典'
    提供方:str
    默认输入:list
    默认上下文窗口:object
    默认最大输出:object
    协议:object=None
    基址:object=None
    模型:object=None
    模型覆盖:object=None
    兼容:object=None

__all__=(#仅中文公开名
    '无费用','模态列表','思考档位列表','受支持思考格式',
    '目录提供方表','目录提供方','目录提供方标识列表','目录提供方接受密钥',
    '目录模型','解析路由模型','配置错误','目录错误',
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

提供方索引=None#第一次向 pi-ai 要内置提供方后复用

def 已声明输入(已配置):
    '条目声明的模态，空或缺席则无答案'
    if 已配置 is None or len(已配置)==0:
        return None
    return list(已配置)

def 目录提供方表():
    '已安装目录提供方按 id 构造一次。同 id 后出现的覆盖先出现的'
    global 提供方索引
    if 提供方索引 is None:
        提供方索引={}
        for 提供方 in pi_ai.builtinProviders():
            提供方索引[提供方.id]=提供方
    return 提供方索引

def 目录提供方(提供方):
    '按路由取目录提供方，未运来则为 None'
    索引=目录提供方表()
    if 提供方 not in 索引:
        return None
    return 索引[提供方]

def 目录提供方标识列表():
    '已安装 pi-ai 目录运来的每条提供方路由'
    return pi_ai.getBuiltinProviders()

def 目录提供方接受密钥(提供方):
    '目录提供方是否声明 api-key 方法'
    条目=目录提供方(提供方)
    if 条目 is None:
        return False
    认证=条目.auth
    if 认证 is None:
        return False
    return 认证.apiKey is not None

def 模型作字典(模型):
    '把目录模型收成字典以便展开覆盖'
    if 模型 is None:
        return {}
    return dict(vars(模型))

def 目录模型(提供方):
    '一条路由的已安装目录模型，按模型 id 索引。同 id 后出现的覆盖先出现的'
    if 提供方 not in 目录提供方表():
        return {}
    按标识索引={}
    for 模型 in pi_ai.getBuiltinModels(提供方):
        字典=模型作字典(模型)
        按标识索引[字典['id']]=字典
    return 按标识索引

def 非法(提供方,细节):
    '带路由诊断抛出目录错误'
    raise 目录错误(f'llm-pi-ai: provider "{提供方}" {细节}')

def 共用目录协议(默认表):
    '一条目录路由已运来模型所同意的那一条线路协议。空目录或多种协议则没有共用答案'
    协议集合=set()
    for 模型 in 默认表.values():
        协议集合.add(模型['api'])
    if len(协议集合)==1:
        return next(iter(协议集合))
    return None

def 是否正整数(待测值):
    '正整数，含整值浮点。bool 不算'
    if isinstance(待测值,bool):
        return False
    if isinstance(待测值,int):
        return 待测值>0
    if isinstance(待测值,float):
        return 待测值>0 and 待测值.is_integer()
    return False

def 解析模型推理(提供方,条目,目录基):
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
        非法(提供方,f'模型 "{条目["id"]}" 的 reasoningEfforts 是空的；请写明档位，非推理模型写成 false，或省略该字段以沿用目录')
    已声明=[]
    for 档位 in 思考档位列表:
        if 档位 not in 力度:
            continue
        已声明.append((档位,力度[档位]))
    for 档位,线路 in 已声明:
        if 线路 is None:
            if 档位!='off':
                非法(提供方,f'模型 "{条目["id"]}" 的 reasoningEfforts.{档位} 必须给出要发送的线路值；只有 off 可以留空')
        elif len(线路)==0:
            非法(提供方,f'模型 "{条目["id"]}" 的 reasoningEfforts.{档位} 不能是空字符串')
    仅关闭=True
    for 档位,线路 in 已声明:
        if 档位!='off':
            仅关闭=False
            break
    if 仅关闭:
        非法(提供方,f'模型 "{条目["id"]}" 的 reasoningEfforts 除了 off 没有别的档位；请声明思考档，或把非推理模型写成 false')
    #没点名的已知档位钉成不支持，避免留下目录残留
    映射={}
    for 档位 in 思考档位列表:
        if 档位 not in 力度:
            映射[档位]=None
        elif 力度[档位] is not None:
            映射[档位]=力度[档位]
    return {'reasoning':True,'thinkingLevelMap':映射}

def 解析模型兼容(提供方,条目,路由,目录基,协议):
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
            非法(提供方,f'模型 "{条目["id"]}" 写了推理兼容开关，但它的协议是 "{协议}"；thinkingFormat 与 supportsReasoningEffort 只存在于 openai-completions')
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

def 解析路由模型(请求,校验='strict'):
    '在已配置条目下合并已安装目录默认，物化一条路由的目录。请求为目录路由请求；校验为 strict 或 deferred'
    提供方=请求.提供方
    默认表=目录模型(提供方)
    目录方=目录提供方(提供方)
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
    模型错误={}
    for 标识,一条 in 覆盖.items():
        if len(标识)==0:
            非法(提供方,'modelOverrides 有一条空的模型标识')
        if len(默认表)==0:
            非法(提供方,f'为 "{标识}" 写了 modelOverrides，但已安装目录没有这条路由；手写路由必须在 models 里逐条列出模型')
        if len(已配置)>0:
            非法(提供方,f'在 models 列表旁边又为 "{标识}" 写了 modelOverrides；models 已经替换目录，字段请写在条目上')
        if 标识 not in 默认表:
            消息=f'modelOverrides 点了目录里没有的 "{标识}"'
            if 校验=='strict':
                非法(提供方,消息)
            模型错误[标识]='llm-pi-ai: provider "'+提供方+'" '+消息
        if 'id' in 一条:
            非法(提供方,f'modelOverrides 条目 "{标识}" 又写了 id，标识就是字典键')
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
        非法(提供方,'没有解析出任何模型；已安装目录没有这条路由，必须在配置里列出 models')
    路由协议=共用目录协议(默认表)
    if 请求.兼容 is not None:
        路由兼容=请求.兼容
    else:
        路由兼容={}
    路由开了兼容=('thinkingFormat' in 路由兼容) or ('supportsReasoningEffort' in 路由兼容)
    见过的标识=set()
    配置上限={}
    模型列表=[]
    def 物化一条(条目):
        '物化一条模型条目'
        if len(条目['id'])==0:
            非法(提供方,'有一条模型的标识是空的')
        if 条目['id'] in 见过的标识:
            非法(提供方,f'模型 "{条目["id"]}" 列了不止一次')
        见过的标识.add(条目['id'])
        目录基=默认表[条目['id']] if 条目['id'] in 默认表 else None
        #协议、端点、窗口和上限都是条目，再目录，再路由默认
        协议=请求.协议
        if 协议 is None and 目录基 is not None and 'api' in 目录基:
            协议=目录基['api']
        if 协议 is None:
            协议=路由协议
        if 协议 is None:
            非法(提供方,f'模型 "{条目["id"]}" 需要 api；目录没有它，请把路由的 api 设成端点实际使用的协议')
        基址=请求.基址
        if 基址 is None and 目录基 is not None and 'baseUrl' in 目录基:
            基址=目录基['baseUrl']
        if 基址 is None:
            基址=提供方基址
        if 基址 is None:
            非法(提供方,f'模型 "{条目["id"]}" 需要 baseURL；已安装目录没有这条路由')
        窗口=条目['contextWindow'] if 'contextWindow' in 条目 else None
        if 窗口 is None and 目录基 is not None and 'contextWindow' in 目录基:
            窗口=目录基['contextWindow']
        if 窗口 is None:
            窗口=请求.默认上下文窗口
        if not 是否正整数(窗口):
            非法(提供方,f'模型 "{条目["id"]}" 的 contextWindow 必须是正整数')
        上限=条目['maxTokens'] if 'maxTokens' in 条目 else None
        if 上限 is None and 目录基 is not None and 'maxTokens' in 目录基:
            上限=目录基['maxTokens']
        if 上限 is None:
            上限=请求.默认最大输出
        if not 是否正整数(上限):
            非法(提供方,f'模型 "{条目["id"]}" 的 maxTokens 必须是正整数')
        #只有条目自己写了 maxTokens 才记入按次上限，目录继承的不进
        if 'maxTokens' in 条目 and 条目['maxTokens'] is not None:
            配置上限[条目['id']]=条目['maxTokens']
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
        输入=已声明输入(条目['input'] if 'input' in 条目 else None)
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
        物化['contextWindow']=窗口
        物化['maxTokens']=上限
        物化.update(解析模型推理(提供方,条目,目录基))
        路由兼容参数=请求.兼容
        物化.update(解析模型兼容(提供方,条目,路由兼容参数,目录基,协议))
        return 物化
    for 条目 in 条目列表:
        try:
            模型列表.append(物化一条(条目))
        except 目录错误 as 错误:
            if 校验=='strict':
                raise 错误
            模型错误[条目['id']]=str(错误)
            continue
    可服务=[模型 for 模型 in 模型列表 if 模型['id'] not in 模型错误]
    有补全=False
    for 模型 in 可服务:
        if 模型['api']=='openai-completions':
            有补全=True
            break
    #路由级思考开关必须落在 openai-completions 上
    if 路由开了兼容 and not 有补全:
        非法(提供方,'写了推理兼容开关，但这条路由上没有 openai-completions 模型；thinkingFormat 与 supportsReasoningEffort 只存在于该协议')
    return 物化目录(可服务,配置上限,模型错误)
