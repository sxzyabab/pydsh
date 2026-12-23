'''朴素配置是脱掉带 get 的运行时壳后的字典、列表和标量。字段树就是 schemastery 的字典字段，易变由字段自己标记。'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字典字段
from ...依赖.工具 import 是否表达式节点
if 仅类型检查:
    from ...依赖.schemastery import 字段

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

def 是易变(模式:字段)->bool:
    '字段自己标了易变。两种写法都认：属性 易变 与 meta.volatile'
    if getattr(模式,'易变',False) is True:
        return True
    元=getattr(模式,'meta',None)
    return isinstance(元,dict) and 元.get('volatile') is True

def 提取易变表单(模式:字段)->字段|None:
    '只留下标了易变的字段。对象里没有易变子字段时为空'
    if 是易变(模式):
        return 模式
    if isinstance(模式,字典字段) and isinstance(模式.字典结构,dict):
        子字段={}
        for 字段键,孩子 in 模式.字典结构.items():
            选出=提取易变表单(孩子)
            if 选出 is not None:
                子字段[字段键]=选出
        if len(子字段)==0:
            return None
        表单=字典字段()
        表单.字典结构=子字段
        return 表单
    return None

def 投影表单(模式:字段,输入值:object)->object:
    '对象只保留模式里声明的键'
    if isinstance(模式,字典字段) and isinstance(模式.字典结构,dict) and isinstance(输入值,dict) and not 是否表达式节点(输入值):
        结果={}
        for 字段键,孩子 in 模式.字典结构.items():
            if 字段键 not in 输入值:
                continue
            结果[字段键]=投影表单(孩子,输入值[字段键])
        return 结果
    return 输入值

def 是否易变路径(模式:字段,路径:object)->bool:
    '路径落在标了易变的字段上，或落在它下面'
    if 是易变(模式):
        return True
    if len(路径)==0 or not isinstance(模式,字典字段) or not isinstance(模式.字典结构,dict):
        return False
    孩子=模式.字典结构.get(路径[0])
    return 孩子 is not None and 是否易变路径(孩子,路径[1:])

__all__=['转成朴素配置','提取易变表单','投影表单','是否易变路径']
