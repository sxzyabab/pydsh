'''标了密钥的字段会从结果里去掉，路径记在 secrets。省略和显式空值都记，同一路径只留一条。'''
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字典字段,列表字段,复合类型字段
if 仅类型检查:
    from ...依赖.schemastery import 字段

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

def 是密钥(节点:字段|None)->bool:
    '字段上的密钥标记。两种写法都认：属性 密钥 与 meta.secret'
    if getattr(节点,'密钥',False) is True:
        return True
    元=getattr(节点,'meta',None)
    return isinstance(元,dict) and 元.get('secret') is True

def 遍历字段树(节点:字段|None,输入值:object,路径:list|tuple,密钥列表:list)->tuple:
    '返回是否保留，以及保留时的值。密钥不保留'
    #空节点原样留下；密钥字段记入列表并丢掉
    if 节点 is None:
        return True,输入值
    if 是密钥(节点):
        密钥列表.append(密钥痕迹(tuple(路径),True))
        return False,None
    #字典按声明的子字段走，没出现的密钥记 set 为假
    if isinstance(节点,字典字段) and isinstance(节点.字典结构,dict):
        源=输入值 if isinstance(输入值,dict) else None
        重建={} if 源 is not None else None
        if 源 is not None:
            for 字段键,条目 in 源.items():
                if 字段键 not in 节点.字典结构:
                    重建[字段键]=条目
        for 字段键,孩子 in 节点.字典结构.items():
            有子=源 is not None and 字段键 in 源
            子路径=tuple(路径)+(字段键,)
            if not 有子 and 是密钥(孩子):
                密钥列表.append(密钥痕迹(tuple(子路径),False))
                continue
            if not 有子 and not isinstance(孩子,字典字段):
                continue
            保留,剥掉=遍历字段树(孩子,源[字段键] if 有子 else None,子路径,密钥列表)
            if 重建 is not None and 有子 and 保留:
                重建[字段键]=剥掉
        if 重建 is None:
            return True,输入值
        return True,重建
    #列表按下标走内层字段
    if isinstance(节点,列表字段) and isinstance(输入值,list) and len(节点.内容字段)>0:
        内层=节点.内容字段[0]
        结果=[]
        for 下标,条目 in enumerate(输入值):
            保留,剥掉=遍历字段树(内层,条目,tuple(路径)+(str(下标),),密钥列表)
            if 保留:
                结果.append(剥掉)
        return True,结果
    #复合类型按字段表顺序接着剥，有一截丢掉就整段丢掉
    if isinstance(节点,复合类型字段):
        保留,当前=True,None
        尚未行走=True
        for 孩子 in 节点.字段表:
            if 尚未行走:
                保留,当前=遍历字段树(孩子,输入值,路径,密钥列表)
                尚未行走=False
            else:
                保留,当前=遍历字段树(孩子,当前,路径,密钥列表)
            if not 保留:
                return False,None
        if 尚未行走:
            return True,输入值
        return 保留,当前
    return True,输入值

def 计算脱敏(模式对象:字段,输入值:object)->脱敏结果:
    '包内脱敏结果。同一路径只留一条，出现过值则已设为真'
    密钥列表=[]
    有值=输入值 is not None
    保留,剥掉=遍历字段树(模式对象,输入值 if 有值 else None,[],密钥列表)
    if not 有值:
        剥掉=输入值
    elif not 保留:
        剥掉=None
    位置={}
    for 密钥 in 密钥列表:
        路径键=str(密钥.路径)
        先前=位置.get(路径键)
        已设=密钥.已设 or (先前 is not None and 先前.已设 is True)
        位置[路径键]=密钥痕迹(密钥.路径,已设)
    return 脱敏结果(剥掉,tuple(位置.values()))

def 脱敏密钥(模式对象:字段,输入值:object)->脱敏结果:
    '去掉字段树上标了密钥的项。同一路径只留一条，出现过值则 set 为真'
    return 计算脱敏(模式对象,输入值)
