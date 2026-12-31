'两张虚拟表共用的行身份和原始值'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用

class 检查器行工具:
    '检查器表格行的折叠判定'
    @staticmethod
    def 检查器行已折叠(记录行:dict,选择:dict)->bool:
        '手动选择只在当时的展开状态还在时有效，否则用块自己的默认'
        已选=选择.get(记录行['key'])
        if 已选 is not None and 已选.get('state')==记录行.get('disclosure'):
            return 已选['collapsed'] is True
        return 记录行.get('disclosure')=='closed'

class 检查器表格层级:
    '按深度优先顺序藏起合上的后代，并记下粘性祖先'
    def __init__(自身,行列表:list,选择:dict):
        '行列表是完整的深度优先顺序，选择是这张表自己的展开覆盖'
        可见=[]
        自身.按下标={}
        自身.分支=set()
        隐藏深度=None
        for 记录行 in 行列表:
            父键=记录行.get('parent')
            if 父键 is not None:
                自身.分支.add(父键)
            if 记录行.get('disclosure') is not None:
                自身.分支.add(记录行['key'])
            if 隐藏深度 is not None and 记录行['depth']>隐藏深度:
                continue
            if 检查器行工具.检查器行已折叠(记录行,选择):
                隐藏深度=记录行['depth']
            else:
                隐藏深度=None
            自身.按下标[记录行['key']]=len(可见)
            可见.append(记录行)
        自身.可见行=可见

    def 是分支(自身,行键:str)->bool:
        '这一行有没有展开控件'
        return 行键 in 自身.分支#有后代或显式状态

    def 粘性下标(自身,下标:int)->list:
        '视口第一行之上要钉住的祖先，自己是头时也包括自己'
        结果=[]#先从近到远收集，返回前倒成外层在前
        if 下标<0 or 下标>=len(自身.可见行):
            return 结果
        记录行=自身.可见行[下标]
        if 自身.是分支(记录行['key']):
            结果.append(下标)
        while 记录行.get('parent') is not None:
            父下标=自身.按下标.get(记录行['parent'])
            if 父下标 is None:#父被折叠藏掉了
                break
            结果.append(父下标)
            记录行=自身.可见行[父下标]
        结果.reverse()
        return 结果

class 检查器记录源:
    '输入没变时沿用上一次投影，不换快照身份。读值和订阅都由调用方给'
    def __init__(自身,读值:可调用,订源:可调用,投影:可调用|None=None):
        '读值返回当前原始值，订源把监听接到变化来源，投影只在输入变了之后才跑'
        自身.读值=读值
        自身.订源=订源
        自身.投影=投影#None 表示原值就是记录
        自身.先前=未读
        自身.快照=None

    def 读快照(自身)->object:
        '当前原始值对应的稳定记录。值还是同一个对象就不再投影'
        原值=自身.读值()
        if 原值 is not 自身.先前:
            自身.先前=原值
            if 原值 is None:
                自身.快照=None
            elif 自身.投影 is None:
                自身.快照=原值
            else:
                自身.快照=自身.投影(原值)
        return 自身.快照

    def 订(自身,监听:可调用)->object:
        '行失效时通知。退订交给底层来源'
        return 自身.订源(监听)


未读=sentinel('未读')#区分「还没读」和快照就是 None
