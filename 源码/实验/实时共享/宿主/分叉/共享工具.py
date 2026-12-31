'共享会话和它的分叉孩子共用的工具面。表里没有的名字一律拒绝'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..线路json import 线路json工具
__all__=['路径调用','工具档案','工具描述','共享工具档案','共享工具档案表','共享工具名','描述共享工具','补上默认搜索根']

@数据类(frozen=True)
class 路径调用:
    '这次调用点名的路径，以及把规范路径写回参数的函数'
    路径表:object
    改写:object

@数据类(frozen=True)
class 工具档案:
    '共享工具表里的一行'
    名称:str
    档位:str
    无文件副作用:bool
    默认工作区:bool
    解析调用:object

@数据类(frozen=True)
class 工具描述:
    '守卫看到的路径。读不出来时路径是 None'
    路径表:object
    无文件副作用:bool

def 文件路径调用(参数:dict)->路径调用|None:
    '只读 file_path。空的没有'
    路径=参数.get('file_path')
    if not isinstance(路径,str) or 路径=='':
        return None
    def 改写(规范:list)->dict:
        '把检查过的规范路径写回去'
        结果=dict(参数)
        结果['file_path']=规范[0]
        return 结果
    return 路径调用([路径],改写)

def 搜索路径调用(参数:dict)->路径调用|None:
    'path 可以不写，不写就搜获授工作区'
    if 'path' not in 参数:
        def 改写(规范:list)->dict:
            '补上工作区根'
            结果=dict(参数)
            结果['path']=规范[0]
            return 结果
        return 路径调用([],改写)
    路径=参数.get('path')
    if not isinstance(路径,str) or 路径=='':
        return None
    def 改写(规范:list)->dict:
        '换成检查过的根'
        结果=dict(参数)
        结果['path']=规范[0]
        return 结果
    return 路径调用([路径],改写)

def 呈现文件调用(参数:dict)->路径调用|None:
    'files 里每一项都要有路径'
    文件表=参数.get('files')
    if not isinstance(文件表,list):
        return None
    条目=[]
    路径表=[]
    for 文件 in 文件表:
        if not 线路json工具.是记录(文件):
            return None
        路径=文件.get('path')
        if not isinstance(路径,str) or 路径=='':
            return None
        条目.append(文件)
        路径表.append(路径)
    def 改写(规范:list)->dict:
        '按同样顺序写回规范路径'
        新文件=[]
        for 下标,文件 in enumerate(条目):
            一项=dict(文件)
            一项['path']=规范[下标]
            新文件.append(一项)
        结果=dict(参数)
        结果['files']=新文件
        return 结果
    return 路径调用(路径表,改写)

def 无文件调用(参数:object)->路径调用:
    '工具自己声明不碰文件'
    def 改写(规范:list)->object:
        '参数原样交回去'
        return 参数
    return 路径调用([],改写)

共享工具档案表=(
    工具档案('read','view',False,False,文件路径调用),
    工具档案('read_image','view',False,False,文件路径调用),
    工具档案('glob','view',False,True,搜索路径调用),
    工具档案('grep','view',False,True,搜索路径调用),
    工具档案('present','view',False,False,呈现文件调用),
    工具档案('todo_write','view',True,False,无文件调用),
    工具档案('skill','view',True,False,无文件调用),
    工具档案('web_search','view',True,False,无文件调用),
    工具档案('web_fetch','view',True,False,无文件调用),
    工具档案('edit','write',False,False,文件路径调用),
    工具档案('write','write',False,False,文件路径调用),
)

def 共享工具档案(名称:str)->工具档案|None:
    '按名字找档案。表里没有就没有'
    for 档案 in 共享工具档案表:
        if 档案.名称==名称:
            return 档案
    return None

def 共享工具名(档位:str)->list:
    'write 档连 view 的名字一起给。顺序跟表一致'
    名字=[]
    for 档案 in 共享工具档案表:
        if 档案.档位=='view' or 档位=='write':
            名字.append(档案.名称)
    return 名字

def 描述共享工具(名称:str,参数:object)->工具描述:
    '给守卫看这次调用点了哪些路径。读不出来就没有路径'
    档案=共享工具档案(名称)
    if 档案 is None:
        return 工具描述(None,False)
    if 档案.无文件副作用:
        return 工具描述([],True)
    调用=档案.解析调用(参数) if 线路json工具.是记录(参数) else None
    if 调用 is None:
        return 工具描述(None,False)
    return 工具描述(调用.路径表,False)

def 补上默认搜索根(描述:工具描述,名称:str,工作区:str)->工具描述:
    '没写路径但仍会读文件的搜索，用会话工作目录当根'
    档案=共享工具档案(名称)
    if 档案 is None or 档案.默认工作区 is not True or 描述.路径表 is None or len(描述.路径表)>0:
        return 描述
    return 工具描述([工作区],False)
