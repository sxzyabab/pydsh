'从对话元素找到最具体的身份。不比较已经画出来的文字'
from __future__ import annotations
from .文档对象 import 已显示,在聊天内

def 匹配聊天元素(元素:object,对话列:object,锚表:object)->dict|None:
    '工具调用优先于节点、分组和回合。列外面或藏起来的都不算'
    if not 在聊天内(元素,对话列) or not 已显示(对话列) or 元素.closest('[hidden]') is not None:
        return None
    def 最近(选择器:str)->object:
        '最近的匹配必须仍在这列里并且看得到'
        找到=元素.closest(选择器)
        if 找到 is None or not 在聊天内(找到,对话列) or not 已显示(找到):
            return None
        return 找到
    节点=最近('[data-chat-node-key]')
    调用=最近('[data-chat-call-id]')
    分组=最近('[data-chat-group-key]')
    回合元素=最近('[data-chat-turn]')
    预览盒=调用 or 节点 or 分组 or 回合元素
    if 预览盒 is None:
        return None

    #身份从锚表读。布尔和负数不能当回合号
    节点记录=None if 节点 is None else 锚表.取(节点)
    分组记录=None if 分组 is None else 锚表.取(分组)
    回合记录=None if 回合元素 is None else 锚表.取(回合元素)
    回合=None if 回合记录 is None else 回合记录.回合号
    if isinstance(回合,bool) or not isinstance(回合,int) or 回合<0:
        回合=None
    目标={}
    if 节点记录 is not None and 节点记录.键 is not None:
        目标['nodeKey']=节点记录.键
    if 节点记录 is not None and 节点记录.组分 is not None:
        目标['groupPart']=节点记录.组分
    if 节点记录 is not None and 节点记录.种类!='':
        目标['nodeKind']=节点记录.种类
    if 调用 is not None and 调用.getAttribute('data-chat-call-id') is not None:
        目标['callId']=调用.getAttribute('data-chat-call-id')
    if 分组记录 is not None and 分组记录.组键 is not None:
        目标['groupKey']=分组记录.组键
    if 回合 is not None:
        目标['turn']=回合
    return {'element':预览盒,'target':目标}

def 匹配聊天节点行(目标:dict,行表:dict)->str|None:
    '先精确到节点部位，再退到节点、分组、步骤或回合'
    条目=list(行表.items())

    #同一节点里先对部位，对不上就用该节点第一行
    if 目标.get('nodeKey') is not None:
        节点行=[]
        for 行键,记录行 in 条目:
            if 记录行.get('nodeKey')==目标.get('nodeKey'):
                节点行.append((行键,记录行))
        精确=None
        for 行键,记录行 in 节点行:
            if 记录行.get('groupPart')==目标.get('groupPart'):
                精确=(行键,记录行)
                break
        if 精确 is None and len(节点行)>0:
            精确=节点行[0]
        if 精确 is not None:
            return 精确[0]
    if 目标.get('groupKey') is not None:
        for 行键,记录行 in 条目:
            if 记录行.get('groupKey')==目标.get('groupKey') and 记录行.get('nodeKey') is None:
                return 行键

    #没有步骤时用这一回合的第一行，对不上再退回回合
    if 目标.get('turn') is None:
        return None
    回合行=[]
    for 行键,记录行 in 条目:
        if 记录行.get('turn')==目标.get('turn'):
            回合行.append((行键,记录行))
    if len(回合行)==0:
        return None
    if 目标.get('step') is None:
        return 回合行[0][0]
    for 行键,记录行 in 回合行:
        if 记录行.get('step')==目标.get('step'):
            return 行键
    return 回合行[0][0]
