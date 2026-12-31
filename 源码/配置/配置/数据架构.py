'''朴素配置是脱掉带 get 的运行时壳后的字典、列表和标量。

易变由字段自己标记：pydantic 字段看类型标注上的 易变()。
'''
from __future__ import annotations
lazy import pydantic#模型类判定
lazy from .标记 import 标注工具
lazy from ...依赖.工具 import 是否表达式节点

__all__=['转成朴素配置','提取易变表单','投影表单','是否易变路径','模型类工具']


def 转成朴素配置(输入值:object)->object:
    '脱掉带 get 的运行时壳，留下字典、列表和标量'
    取值方法=getattr(输入值,'get',None)
    if callable(取值方法) and not isinstance(输入值,(dict,list,str,bytes,int,float,bool,type(None))):
        return 转成朴素配置(输入值.get())
    if isinstance(输入值,list):
        return [转成朴素配置(列表项) for 列表项 in 输入值]
    if isinstance(输入值,dict):
        return {字段键:转成朴素配置(孩子) for 字段键,孩子 in 输入值.items()}
    return 输入值


class 模型类工具:
    '判定节点是不是 pydantic 模型类'

    @staticmethod
    def 是模型类(节点:object)->bool:
        '只认 pydantic 模型类，实例与字段对象都不算'
        return isinstance(节点,type) and issubclass(节点,pydantic.BaseModel)


def 提取易变表单(模式:object)->object|None:
    '只留下标了易变的字段。对象里没有易变子字段时为空'
    if not 模型类工具.是模型类(模式):
        return None
    子字段={}
    for 字段名,字段信息 in 模式.model_fields.items():
        if 标注工具.是否易变(字段信息.annotation):
            子字段[字段名]=字段信息.annotation
    if len(子字段)==0:
        return None
    return pydantic.create_model('易变表单_'+模式.__name__,**{
        字段名:(标注,None) for 字段名,标注 in 子字段.items()
    })


def 投影表单(模式:object,输入值:object)->object:
    '对象只保留模式里声明的键'
    if 模型类工具.是模型类(模式) and isinstance(输入值,dict) and not 是否表达式节点(输入值):
        别名表={}
        for 字段名,字段信息 in 模式.model_fields.items():
            别名表[字段信息.alias if 字段信息.alias is not None else 字段名]=字段名
        结果={}
        for 键,值 in 输入值.items():
            字段名=别名表.get(键)
            if 字段名 is None:
                continue
            结果[键]=投影表单(模式.model_fields[字段名].annotation,值)
        return 结果
    return 输入值


def 是否易变路径(模式:object,路径:object)->bool:
    '路径落在标了易变的字段上，或落在它下面'
    if 模型类工具.是模型类(模式):
        自身易变=False
    else:
        标注=getattr(模式,'annotation',None)
        自身易变=标注 is not None and 标注工具.是否易变(标注)
    if 自身易变:
        return True
    if len(路径)==0 or not 模型类工具.是模型类(模式):
        return False
    for 字段名,字段信息 in 模式.model_fields.items():
        别名=字段信息.alias if 字段信息.alias is not None else 字段名
        if 路径[0]==别名 or 路径[0]==字段名:
            return 是否易变路径(字段信息.annotation,路径[1:])
    return False
