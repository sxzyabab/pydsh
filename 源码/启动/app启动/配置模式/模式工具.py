'模式投影用的注解复制、常量模式、可空与表达式化'
from __future__ import annotations
from collections.abc import Callable as 可调用
import json,math,re
from ..异常 import 启动错误
from .模式识别 import 是否原生模式

__all__=[
    '偶发键','继承名','json值','常量','re_escape','可空','表达式化','校验易变放置','取值','带元',
]

偶发键=frozenset(('parent','start','end','raw','references','resolved'))

继承名=tuple(object.__dict__.keys())

def json值(值:object,空化未定义:bool=False)->object:
    '复制 JSON 兼容注解，不把非 JSON 默认值悄悄转换'
    def 访问(项:object,活动:set):
        '拒绝环与非 JSON'
        if 空化未定义 and 项 is None:
            return
        if 项 is None or isinstance(项,(str,bool)):
            return
        if isinstance(项,(int,float)) and not isinstance(项,bool) and math.isfinite(项):
            return
        if not isinstance(项,(dict,list)):
            raise 启动错误('模式注解与 JSON 不兼容')
        身份=id(项)
        if 身份 in 活动:
            raise 启动错误('模式注解含有循环')
        活动.add(身份)
        if isinstance(项,dict):
            for 子 in 项.values():
                访问(子,活动)
        else:
            for 子 in 项:
                访问(子,活动)
        活动.remove(身份)
    访问(值,set())
    文本=json.dumps(值,ensure_ascii=False,allow_nan=False,default=_json默认)
    return json.loads(文本)

def _json默认(项:object):
    '禁止非 JSON'
    raise 启动错误('模式注解含有非 JSON 对象')

def 常量(值:object,对象比较:可调用)->dict:
    '原生常量相等把省略与空成员同等对待'
    if isinstance(值,list):
        结果={'type':'array','minItems':len(值),'maxItems':len(值),'items':False}
        if len(值)>0:
            结果['prefixItems']=[常量(常量项,对象比较) for 常量项 in 值]
        return 结果
    if 值 is not None and isinstance(值,dict):
        对象比较()
        属性={键:常量(子,对象比较) for 键,子 in 值.items()}
        必需=[键 for 键 in 属性 if 键 not in 继承名 and 值.get(键) is not None]
        模式='|'.join(re_escape(键) for 键 in 继承名)
        结果={
            'type':'object','properties':属性,'additionalProperties':{'type':'null'},
            'patternProperties':{'^(?:'+模式+')$':{}},
        }
        if len(必需)>0:
            结果['required']=必需
        return 结果
    return {'const':值}

def re_escape(文本:str)->str:
    '正则转义'
    return re.escape(文本)

def 可空(核心:object,接受:bool)->object:
    '加减 null 接受'
    if isinstance(核心,bool):
        if 接受:
            return 核心 or {'type':'null'}
        return 核心 and {'not':{'type':'null'}}
    类型=核心.get('type')
    类型列=[类型] if isinstance(类型,str) else 类型
    if 类型列 is None:
        if 接受:
            return {'anyOf':[核心,{'type':'null'}]}
        拷贝=dict(核心)
        拷贝['not']={'type':'null'}
        return 拷贝
    if 接受:
        合并=[]
        for 类型名 in 类型列+['null']:
            if 类型名 not in 合并:
                合并.append(类型名)
        类型列=合并
    else:
        类型列=[类型名 for 类型名 in 类型列 if 类型名!='null']
    if len(类型列)==0:
        return False
    拷贝=dict(核心)
    拷贝['type']=类型列[0] if len(类型列)==1 else 类型列
    return 拷贝

def 表达式化(模式:dict,值位置:bool=True,启用:bool=True)->dict:
    '只在配置值位置加表达式备选'
    结果=dict(模式)
    if 模式.get('properties') is not None:
        结果['properties']={键:表达式化(子,True,启用) for 键,子 in 模式['properties'].items()}
    for 键 in ('items','additionalProperties'):
        if 键 in 模式:
            结果[键]=False if 模式[键] is False else 表达式化(模式[键],True,启用)
    if 模式.get('propertyNames') is not None:
        结果['propertyNames']=表达式化(模式['propertyNames'],False,False)
    if 模式.get('prefixItems') is not None:
        结果['prefixItems']=[表达式化(子,True,启用) for 子 in 模式['prefixItems']]
    if 模式.get('anyOf') is not None:
        结果['anyOf']=[表达式化(子,False,启用) for 子 in 模式['anyOf']]
    if 'not' in 模式:
        结果['not']=表达式化(模式['not'],False,False)
    if not 值位置 or not 启用:
        return 结果
    注解={}
    for 键 in ('title','description','default','$comment','x-cordis'):
        if 键 in 结果:
            注解[键]=结果[键]
            del 结果[键]
    return dict(注解,anyOf=[结果,{'$ref':'#/$defs/loaderExpression'}])

def 校验易变放置(节点:object,路径:str,阻塞:bool=False,见过的节点:dict|None=None):
    '不求值、不调用未解析惰性构建器'
    if 见过的节点 is None:
        见过的节点={}
    身份=id(节点)
    状态=见过的节点.get(身份)
    if 状态 is None:
        状态=set()
        见过的节点[身份]=状态
    if 阻塞 in 状态:
        return
    状态.add(阻塞)
    元=节点.meta if hasattr(节点,'meta') else 节点.get('meta') or {}
    if 元.get('volatile') and 阻塞:
        raise 启动错误(路径+'：易失字段需要固定的对象路径，且外层不能再有易失字段')
    嵌套=阻塞 or bool(元.get('volatile'))
    字典=节点.dict if hasattr(节点,'dict') else 节点.get('dict')
    if 字典:
        for 键,子 in 字典.items():
            校验易变放置(子,路径+'/'+键,嵌套,见过的节点)
    键模式=节点.sKey if hasattr(节点,'sKey') else 节点.get('sKey')
    if 键模式 is not None:
        校验易变放置(键模式,路径+'/keys',True,见过的节点)
    内部=节点.inner if hasattr(节点,'inner') else 节点.get('inner')
    类型=节点.type if hasattr(节点,'type') else 节点.get('type')
    if 内部 is not None and (类型!='lazy' or 是否原生模式(内部)):
        校验易变放置(内部,路径+'/inner',True,见过的节点)
    列表=节点.list if hasattr(节点,'list') else 节点.get('list')
    if 列表:
        for 下标,子 in enumerate(列表):
            校验易变放置(子,f'{路径}/{下标}',True,见过的节点)

def 取值(节点:object,名:str,缺省:object=None)->object:
    '对象或 dict 取值'
    if isinstance(节点,dict):
        return 节点.get(名,缺省)
    return getattr(节点,名,缺省)

def 带元(节点:object,元:dict)->object:
    '浅拷贝并换元'
    if isinstance(节点,dict):
        拷贝=dict(节点)
        拷贝['meta']=元
        return 拷贝
    class 包装:
        '带替换元的包装'
    包装=包装()
    包装.__dict__.update(getattr(节点,'__dict__',{}))
    for 属性名 in ('type','meta','dict','inner','sKey','list','value','builder'):
        if hasattr(节点,属性名):
            setattr(包装,属性名,getattr(节点,属性名))
    包装.meta=元
    return 包装
