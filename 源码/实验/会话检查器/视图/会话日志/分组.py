'回合和步骤的开始结束只补充祖先，不新造日志，也不改顺序'
from __future__ import annotations

class 会话日志分组:
    '沿当前已加载日志走一遍。缺了开始事件就不造标题行'
    def __init__(自身):
        '还没有打开的回合或步骤'
        自身.回合=None
        自身.步骤头=None

    def 追加(自身,记录行:dict,事件:dict)->dict:
        '把记录放进还开着的步骤或回合。结束记录是该范围的最后一个子行'
        类型=事件.get('type')
        if 类型=='turn/start':
            自身.步骤头=None
            标题行=dict(记录行)
            标题行['disclosure']='open'
            自身.回合=标题行
            return 标题行
        if 类型=='step/start':
            标题行=自身.子行(记录行,自身.回合)
            标题行=dict(标题行)
            标题行['disclosure']='open'
            自身.步骤头=标题行
            return 标题行
        if 类型=='step/end':
            结果=自身.子行(记录行,自身.步骤头 if 自身.步骤头 is not None else 自身.回合)
            自身.步骤头=None
            return 结果
        if 类型=='turn/end':
            结果=自身.子行(记录行,自身.回合)
            自身.步骤头=None
            自身.回合=None
            return 结果
        return 自身.子行(记录行,自身.步骤头 if 自身.步骤头 is not None else 自身.回合)

    def 子行(自身,记录行:dict,父行:dict|None)->dict:
        '没有父就保持原行，有父则加上父键和更深一层'
        if 父行 is None:
            return 记录行
        子记录=dict(记录行)#不改调用方的行
        子记录['parent']=父行['key']
        子记录['depth']=父行['depth']+1
        return 子记录
