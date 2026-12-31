'用插件当前提供的端点核对所有者提交的选择。没有勾任何端点时，记录上就不写这个字段'
from __future__ import annotations
lazy from ..线路json import 线路json工具
__all__=['读查看者能力选择','能力不合法','插件不认识','端点未提供']

class 能力拒绝:
    '查看者能力选择没有通过'

class 能力不合法(能力拒绝):
    '提交不是插件端点选择'

class 插件不认识(能力拒绝):
    '这个插件没有提供查看者端点'
    def __init__(自身,插件:str):
        自身.插件=插件

class 端点未提供(能力拒绝):
    '勾选的端点不在该插件提供的集合里'
    def __init__(自身,插件:str,种类:str,端点:str):
        自身.插件=插件
        自身.种类=种类
        自身.端点=端点

def 读取端点名(候选:object)->list|None:
    '非空字符串数组才收下'
    if not isinstance(候选,list):
        return None
    名字=[]
    for 端点 in 候选:
        if not isinstance(端点,str) or 端点=='':
            return None
        名字.append(端点)
    return 名字

def 读查看者能力选择(提供:list,输入:object)->object:
    '按提供顺序分组。整份提交都不暴露时，选择是 None'
    #不是列表就整份拒绝
    if not isinstance(输入,list):
        return 能力不合法()

    #按插件核对端点。不认识或不在提供里就拒绝
    按插件={组['plugin']:组 for 组 in 提供}
    选中组={}
    for 提交项 in 输入:
        if not 线路json工具.是记录(提交项):
            return 能力不合法()
        插件=提交项.get('plugin')
        if not isinstance(插件,str) or 插件=='':
            return 能力不合法()
        可读=读取端点名(提交项.get('readable'))
        可写=读取端点名(提交项.get('writable'))
        if 可读 is None or 可写 is None:
            return 能力不合法()
        组=按插件.get(插件)
        if 组 is None:
            return 插件不认识(插件)
        选择=选中组.get(插件)
        if 选择 is None:
            选择={'readable':set(),'writable':set()}
        for 种类,端点表 in (('readable',可读),('writable',可写)):
            for 端点 in 端点表:
                if 端点 not in 组[种类]:
                    return 端点未提供(插件,种类,端点)
                选择[种类].add(端点)
        选中组[插件]=选择

    #按提供顺序写出。一个都不暴露则选择是 None
    选择表=[]
    for 组 in 提供:
        选择=选中组.get(组['plugin'])
        if 选择 is None:
            continue
        可读=sorted(选择['readable'])
        可写=sorted(选择['writable'])
        if len(可读)==0 and len(可写)==0:
            continue
        选择表.append({'plugin':组['plugin'],'readable':可读,'writable':可写})
    if len(选择表)==0:
        return {'ok':True,'selection':None}
    return {'ok':True,'selection':选择表}
