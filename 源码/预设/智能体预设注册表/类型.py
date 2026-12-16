'智能体预设注册表的取值形态：声明元数据、世代与作用域绑定'
from dataclasses import dataclass as 数据类
from .挂载 import 预设挂载

__all__=['智能体预设信息','世代','定义','作用域绑定','预设排序键']

@数据类(eq=False)
class 智能体预设信息:
    '一条声明的当前元数据。缺席的展示字段用空值'
    标识:object
    名称:str=''
    说明:str=''
    次序:object=None
    损坏说明:object=None

@数据类(eq=False)
class 世代:
    '一份已激活的修订，以及有多少人在用它'
    作用域:object
    作用域键:object
    挂载:预设挂载
    用户数:int=0
    已退役:bool=False

@数据类(eq=False)
class 定义:
    '一条声明。激活失败时 损坏 有说明，世代 为空'
    配置:dict
    上下文:object
    世代:object=None
    损坏:object=None

@数据类(eq=False)
class 作用域绑定:
    '一个作用域键接到哪一份修订，以及可改接它的句柄'
    父绑定句柄:object
    世代:世代

def 预设排序键(预设项):
    '次序缺席排到最后，同次序按标识'
    次序=float('inf') if 预设项.次序 is None else 预设项.次序
    return (次序,预设项.标识)
