'模式投影用的注解处理：给配置值位置挂上 !!js 表达式备选'
from __future__ import annotations

__all__=['表达式化']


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
