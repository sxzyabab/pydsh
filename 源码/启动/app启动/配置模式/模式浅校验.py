'对生成模式做默认值字面校验，不求值也不调用任何回调'
from __future__ import annotations
__all__=['浅校验']

def 浅校验(模式:object,值:object)->bool:
    '对生成模式做默认值字面校验'
    #布尔模式直接成否；const、anyOf、not 先于类型判断。
    if 模式 is True:
        return True
    if 模式 is False:
        return False
    if not isinstance(模式,dict):
        return True
    if 'const' in 模式:
        return 值==模式['const']
    if 'anyOf' in 模式:
        return any(浅校验(分支,值) for 分支 in 模式['anyOf'])
    if 'not' in 模式 and 浅校验(模式['not'],值):
        return False
    类型=模式.get('type')
    类型列=[类型] if isinstance(类型,str) else (类型 or [])
    if len(类型列)>0:
        命中=False
        if 'null' in 类型列 and 值 is None:
            命中=True
        if 'boolean' in 类型列 and isinstance(值,bool):
            命中=True
        if 'string' in 类型列 and isinstance(值,str):
            命中=True
        if 'number' in 类型列 and isinstance(值,(int,float)) and not isinstance(值,bool):
            命中=True
        if 'integer' in 类型列 and isinstance(值,int) and not isinstance(值,bool):
            命中=True
        if 'array' in 类型列 and isinstance(值,list):
            命中=True
        if 'object' in 类型列 and isinstance(值,dict):
            命中=True
        if not 命中:
            return False
    #长度、范围、条目和必填键只在对应类型上检查。
    if isinstance(值,str):
        if 'minLength' in 模式 and len(值)<模式['minLength']:
            return False
        if 'maxLength' in 模式 and len(值)>模式['maxLength']:
            return False
    if isinstance(值,(int,float)) and not isinstance(值,bool):
        if 'minimum' in 模式 and 值<模式['minimum']:
            return False
        if 'maximum' in 模式 and 值>模式['maximum']:
            return False
        if 'multipleOf' in 模式 and 模式['multipleOf']!=0 and (值%模式['multipleOf'])!=0:
            return False
    if isinstance(值,list):
        if 'minItems' in 模式 and len(值)<模式['minItems']:
            return False
        if 'maxItems' in 模式 and len(值)>模式['maxItems']:
            return False
        条目模式=模式.get('items')
        if 条目模式 is False and len(值)>len(模式.get('prefixItems') or []):
            return False
        if isinstance(条目模式,dict) or 条目模式 is True:
            for 子 in 值:
                if not 浅校验(条目模式,子):
                    return False
        前=模式.get('prefixItems') or []
        for 下标,子模式 in enumerate(前):
            if 下标>=len(值):
                break
            if not 浅校验(子模式,值[下标]):
                return False
    if isinstance(值,dict):
        必需=模式.get('required') or []
        for 键 in 必需:
            if 键 not in 值:
                return False
        属性=模式.get('properties') or {}
        for 键,子 in 值.items():
            if 键 in 属性:
                if not 浅校验(属性[键],子):
                    return False
            else:
                额外=模式.get('additionalProperties')
                if 额外 is False:
                    return False
                if isinstance(额外,dict) or 额外 is True:
                    if not 浅校验(额外,子):
                        return False
    return True
