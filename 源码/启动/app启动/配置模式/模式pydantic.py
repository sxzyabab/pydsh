'把 pydantic 模型类投影成配置文档与设置页用的 JSON Schema，不执行其校验器'
from __future__ import annotations
lazy from .模式工具 import 表达式化

__all__=['投影pydantic']


def 投影pydantic(根:type)->dict:
    '把 pydantic 模型类投影成一份 JSON Schema；嵌套模型进 $defs'
    模式=根.model_json_schema(ref_template='#/$defs/{model}')
    定义=dict(模式.pop('$defs',{}))
    模式.pop('title',None)#条目本身已经有名字，模型名只是内部标识
    必需=模式.pop('required',None)
    模式['additionalProperties']=False#与 extra=forbid 一致
    return {
        'schema':表达式化(模式),
        'definitions':{键:表达式化(值,False) for 键,值 in 定义.items()},
        'acceptsMissing':not 必需,
    }
