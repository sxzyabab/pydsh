'只从这一份差异里的文件推出目录树'
from __future__ import annotations
__all__=['建立变更文件树','筛选文件树']


def 收集子节点(目录:dict)->list:
    '只有一个子目录的路径合并显示。目录在前，文件在后'
    目录节点=[]
    for 子目录 in 目录['directories'].values():
        叶目录=子目录
        显示名=子目录['name']
        while len(叶目录['files'])==0 and len(叶目录['directories'])==1:
            for 下一目录 in 叶目录['directories'].values():
                显示名=显示名+'/'+下一目录['name']
                叶目录=下一目录
        目录节点.append({'kind':'directory','path':叶目录['path'],'name':显示名,'children':收集子节点(叶目录)})
    文件节点=[]
    for 文件 in 目录['files']:
        斜杠=文件['path'].rfind('/')
        显示名=文件['path'] if 斜杠<0 else 文件['path'][斜杠+1:]
        文件节点.append({'kind':'file','path':文件['path'],'name':显示名,'file':文件})

    def 排序(节点表:list)->list:
        '按名称稳定排序'
        return sorted(节点表,key=lambda 节点:节点['name'])

    return 排序(目录节点)+排序(文件节点)


def 建立变更文件树(文件表:list)->list:
    '目录优先。只有一个子目录的链合并'
    根目录={'path':'','name':'','directories':{},'files':[]}
    for 文件 in 文件表:
        当前目录=根目录
        for 目录名 in 文件['path'].split('/')[:-1]:
            子目录=当前目录['directories'].get(目录名)
            if 子目录 is None:
                路径=目录名 if 当前目录['path']=='' else 当前目录['path']+'/'+目录名
                子目录={'path':路径,'name':目录名,'directories':{},'files':[]}
                当前目录['directories'][目录名]=子目录
            当前目录=子目录
        当前目录['files'].append(文件)
    return 收集子节点(根目录)


def 筛选文件树(节点表:list,查询:str)->list:
    '留下匹配的文件和它的祖先。空查询就是整棵树'
    筛选词=查询.strip().lower()
    if 筛选词=='':
        return 节点表
    结果=[]
    for 节点 in 节点表:
        if 节点['kind']=='file':
            路径表=[节点['path'],节点['file'].get('previousPath') or '']
            if any(筛选词 in 路径.lower() for 路径 in 路径表):
                结果.append(节点)
            continue
        子节点=筛选文件树(节点['children'],筛选词)
        if len(子节点)>0:
            副本=dict(节点)
            副本['children']=子节点
            结果.append(副本)
    return 结果
