'菜单名册的纯数据。归约本体只被控制器用一次，写在控制器里'
from __future__ import annotations
__all__=['菜单关闭','铺分组','精确匹配']

菜单关闭={
    'open':False,
    'hit':None,
    'generation':0,
    'groups':[],
    'highlight':None,
}

def 铺分组(状态:dict,源列表:list)->dict:
    '按名册换成等待中的分组，并清掉高亮'
    组列=[]
    for 源 in 源列表:
        组={'source':源.源名,'status':'pending','items':[]}
        if 源.显示组标题 is False:#只有明确关掉才写上这个键
            组['showGroupTitle']=False
        组列.append(组)
    下一=dict(状态)
    下一['groups']=组列
    下一['highlight']=None
    return 下一

def 精确匹配(组列表:list,源名:str,名字:str)->dict|None:
    '在一个源的就绪组里按名字精确查找。组不在、未就绪或没有这个名字则为 None'
    组=None
    for 项 in 组列表:
        if 项['source']==源名:
            组=项
            break
    if 组 is None or 组['status']!='ready':
        return None
    for 候选 in 组['items']:
        if 候选['name']==名字:
            return 候选
    return None
