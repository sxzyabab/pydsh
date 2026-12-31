'识别可投影的 Config 模式：只认 pydantic 模型类'
from __future__ import annotations
lazy import pydantic

__all__=['装载器表达式模式','是否pydantic模式']

装载器表达式模式={
    'type':'object','properties':{'__jsExpr':{'type':'string'}},'required':['__jsExpr'],
    'description':'Cordis 条目列表解析器中 YAML !!js 标量的惰性表示。其结果只在运行时求值并校验。插值会忽略标记对象上的额外字段。',
}


def 是否pydantic模式(值:object)->bool:
    '只认 pydantic 模型类，实例与字段对象都不算'
    return isinstance(值,type) and issubclass(值,pydantic.BaseModel)
