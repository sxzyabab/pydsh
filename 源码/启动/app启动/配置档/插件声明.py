'包级插件清单：一个发行版声明它贡献哪些插件模块，不 import 就能读'
from __future__ import annotations
lazy import os
lazy import importlib.metadata as 元数据
lazy from .模块回退 import 模块所属发行版,发行版目录,解析优先序
lazy from ....依赖.cordis import 默认插件槽

__all__=['插件入口点组','组合包入口点组','读取默认插件包','解析插件模块名','读取插件属性名','校验属性名','模块可寻址']

插件入口点组='pydsh.plugin'#包声明可寻址插件模块用这个 entry point 组
组合包入口点组='pydsh.bundle'#包声明配置层补丁用这个 entry point 组

################################ 声明读取 ################################

def 读取默认插件包(发行名:str,模块目录:str)->tuple:
    '读一个发行版声明的默认插件包。返回 (模块名, 属性名) 的有序元组'
    目录=发行版目录(模块目录,发行名)
    if 目录 is None:
        return ()
    return _声明于目录(目录)

def _声明于目录(包目录:str)->tuple:
    '从发行版元数据读 pydsh.plugin 入口点。每个入口点是一条可寻址模块'
    结果=[]
    for 入口点 in 元数据.entry_points(group=插件入口点组):
        发行版=入口点.dist
        if 发行版 is None:
            continue
        if os.path.realpath(str(发行版._path))!=os.path.realpath(包目录):
            continue
        模块名,属性名=_拆值(入口点.value)
        if 模块名 is None:
            continue
        结果.append((模块名,属性名))
    return tuple(结果)

def _拆值(值:str)->tuple:
    '把 “模块:属性” 拆成两段。没有属性段时属性名为 None'
    if not isinstance(值,str) or 值.strip()=='':
        return None,None
    文本=值.strip()
    冒号=文本.find(':')
    if 冒号<0:
        return 文本,None
    模块名=文本[:冒号].strip()
    属性名=文本[冒号+1:].strip()
    if 模块名=='':
        return None,None
    return 模块名,属性名 if 属性名!='' else None

################################ 可寻址判定 ################################

def 解析插件模块名(模块名:str,配置目录:str)->tuple:
    '把一个插件模块名解析成 (发行名, 模块名)。未在 pydsh.plugin 里声明时没有'
    for 模块目录 in 解析优先序(配置目录):
        结果=_在某目录判定(模块名,模块目录)
        if 结果[0] is not None:
            return 结果
    return None,None

def _在某目录判定(模块名:str,模块目录:str)->tuple:
    '在一个 site-packages 里判定可寻址性'
    顶层=模块名.split('.')[0]
    目录=模块所属发行版(顶层,模块目录)
    if 目录 is None:
        return None,None
    发行版=元数据.PathDistribution(目录)
    发行名=发行版.metadata['Name']
    if not isinstance(发行名,str) or 发行名.strip()=='':
        return None,None
    允许=set(项[0] for 项 in _声明于目录(目录))
    if 模块名 in 允许:
        return 发行名,模块名
    #包根也在声明里时，允许它下面的任意子模块
    for 候选 in 允许:
        if 模块名.startswith(候选+'.'):
            return 发行名,模块名
    return None,None

def 读取插件属性名(模块名:str,配置目录:str)->str|None:
    '该模块在声明里给出的属性名。声明里没写属性时没有'
    for 模块目录 in 解析优先序(配置目录):
        顶层=模块名.split('.')[0]
        目录=模块所属发行版(顶层,模块目录)
        if 目录 is None:
            continue
        for 声明模块名,属性名 in _声明于目录(目录):
            if 声明模块名==模块名:
                return 属性名
    return None

def 校验属性名(模块名:str,属性名:object)->str|None:
    '声明右侧的属性名必须落在默认插件槽位里。不合规时给出原因'
    if 属性名 is None:
        return None
    if 属性名 not in 默认插件槽:
        return ('模块 '+模块名+' 的声明属性必须是 '
                +'、'.join(默认插件槽)+' 之一，收到的是 '+str(属性名))
    return None

def 模块可寻址(模块名:str,配置目录:str)->bool:
    '该插件模块名是否被它的发行版声明为可寻址'
    发行名,_=解析插件模块名(模块名,配置目录)
    return 发行名 is not None
