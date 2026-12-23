'识别原生 Schemastery 图，以及正则可移植性判断'
from __future__ import annotations
from collections.abc import Callable as 可调用
import re

__all__=['装载器表达式模式','是否原生模式','可移植源','创建模式检查']

装载器表达式模式={
    'type':'object','properties':{'__jsExpr':{'type':'string'}},'required':['__jsExpr'],
    'description':'Cordis 条目列表解析器中 YAML !!js 标量的惰性表示。其结果只在运行时求值并校验。插值会忽略标记对象上的额外字段。',
}

def 是否原生模式(值:object)->bool:
    '识别原生 Schemastery 图协议，不调用校验器或序列化钩'
    if 值 is None:
        return False
    类型=getattr(值,'type',None)
    元=getattr(值,'meta',None)
    return isinstance(类型,str) and 元 is not None and isinstance(元,dict)

def 可移植源(源:str,标志:str='')->bool:
    '不执行正则，只判断能否作为标准 pattern 约束'
    if 标志!='' and 标志!='u':
        return False
    try:
        re.compile(源)
    except re.error:
        return False
    if 标志=='u':
        return True
    if re.search(r'\\[pP]|\\u\{|\\x\{',源) is not None:
        return False
    return True

def 创建模式检查()->可调用:
    '返回兼容谓词；解析从不对配置值执行正则'
    return 可移植源
