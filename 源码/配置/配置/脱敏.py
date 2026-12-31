'''标了密钥的字段会从结果里去掉，路径记在 secrets。省略和显式空值都记，同一路径只留一条。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import get_args,get_origin
lazy import pydantic#模型类判定与实例落盘
lazy from .标记 import 密钥,标注工具

__all__=['密钥痕迹','脱敏结果','脱敏工具','脱敏密钥']


@数据类(frozen=True)
class 密钥痕迹:
    '一条被剥掉或没出现的密钥路径'
    路径:tuple
    已设:bool

    def 转字典(自身)->dict:
        '描述里按 path、set 读'
        return {'path':list(自身.路径),'set':自身.已设}


@数据类(frozen=True)
class 脱敏结果:
    '剥掉密钥之后的值和痕迹。离开本包时再组回原键'
    保留值:object
    密钥:tuple

    def 转字典(自身)->dict:
        '调用方按 value、secrets 读'
        return {'value':自身.保留值,'secrets':[一项.转字典() for 一项 in 自身.密钥]}


class 模型类工具:
    '判定节点是不是 pydantic 模型类'

    @staticmethod
    def 是模型类(节点:object)->bool:
        '只认 pydantic 模型类，实例与字段对象都不算'
        return isinstance(节点,type) and issubclass(节点,pydantic.BaseModel)


class 脱敏工具:
    '按模式剥掉标了密钥的字段'

    @staticmethod
    def 计算脱敏(模式对象:object,输入值:object)->脱敏结果:
        '包内脱敏结果。同一路径只留一条，出现过值则已设为真'
        def 遍历字段树(节点:object,输入值:object,路径:tuple,密钥列表:list)->tuple:
            '返回是否保留，以及保留时的值。密钥不保留'
            #空节点原样留下
            if 节点 is None:
                return True,输入值
            #模型类：按 model_fields 递归，字段名与 alias 都认
            if 模型类工具.是模型类(节点):
                源=输入值.model_dump(by_alias=True) if isinstance(输入值,pydantic.BaseModel) else (输入值 if isinstance(输入值,dict) else None)
                重建={} if 源 is not None else None
                if 源 is not None:
                    for 字段键,条目 in 源.items():
                        if 字段键 not in 节点.model_fields and all(信息.alias!=字段键 for 信息 in 节点.model_fields.values()):
                            重建[字段键]=条目#模型不认的键原样留下
                for 字段名,字段信息 in 节点.model_fields.items():
                    别名=字段信息.alias if 字段信息.alias is not None else 字段名
                    键=字段名 if 源 is not None and 字段名 in 源 else 别名#populate_by_name 下两种写法都收
                    有子=源 is not None and 键 in 源
                    子路径=路径+(别名,)
                    是密钥标记=any(isinstance(项,密钥) for 项 in 标注工具.字段标记(字段信息.annotation))
                    if not 有子 and 是密钥标记:
                        密钥列表.append(密钥痕迹(子路径,False))#缺席的密钥也记，已设为假
                        continue
                    if not 有子 and not 模型类工具.是模型类(字段信息.annotation):
                        continue#缺席的标量不用走，缺席的嵌套模型要进去记它的密钥
                    保留,剥掉=遍历字段树(字段信息.annotation,源[键] if 有子 else None,子路径,密钥列表)
                    if 重建 is not None and 有子 and 保留:
                        重建[键]=剥掉
                if 重建 is None:
                    return True,输入值
                return True,重建
            #模型字段的容器标注：列表按下标走，字典按值走
            来源=get_origin(节点)
            if 来源 is list and isinstance(输入值,list):
                参数=get_args(节点)
                if len(参数)==0:
                    return True,输入值
                结果=[]
                for 下标,条目 in enumerate(输入值):
                    保留,剥掉=遍历字段树(参数[0],条目,路径+(str(下标),),密钥列表)
                    if 保留:
                        结果.append(剥掉)
                return True,结果
            if 来源 is dict and isinstance(输入值,dict):
                参数=get_args(节点)
                if len(参数)<2:
                    return True,输入值
                结果={}
                for 字段键,条目 in 输入值.items():
                    保留,剥掉=遍历字段树(参数[1],条目,路径+(字段键,),密钥列表)
                    if 保留:
                        结果[字段键]=剥掉
                return True,结果
            return True,输入值

        密钥列表=[]
        有值=输入值 is not None
        保留,剥掉=遍历字段树(模式对象,输入值 if 有值 else None,(),密钥列表)
        if not 有值:
            剥掉=输入值
        elif not 保留:
            剥掉=None
        位置={}
        for 密钥项 in 密钥列表:
            路径键=str(密钥项.路径)
            先前=位置.get(路径键)
            已设=密钥项.已设 or (先前 is not None and 先前.已设 is True)
            位置[路径键]=密钥痕迹(密钥项.路径,已设)
        return 脱敏结果(剥掉,tuple(位置.values()))


def 脱敏密钥(模式对象:object,输入值:object)->脱敏结果:
    '去掉字段树上标了密钥的项。同一路径只留一条，出现过值则 set 为真'
    return 脱敏工具.计算脱敏(模式对象,输入值)
