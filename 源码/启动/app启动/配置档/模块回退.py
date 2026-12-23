'配置档的模块回退：node_modules 链接、依赖闭包与解析世代'
from __future__ import annotations
import os,json,shutil
from ....工具.主目录路径 import 解析主目录
from ..异常 import 启动错误
from .目录与清单 import 配置目录名

__all__=[#仅中文公开名
    '愈合模块回退','创建配置解析世代','愈合隔离配置模块回退','拆开配置模块回退',
    '读取落地包名','链接配置根','原生包目录',
]

def 原生包目录(父路径:str,包名:str)->str|None:
    '按 Node 风格从父路径向上找 node_modules/包名'
    当前=os.path.dirname(父路径)
    while True:
        候选=os.path.join(当前,'node_modules',包名)
        if os.path.exists(os.path.join(候选,'package.json')):
            return 候选
        上一=os.path.dirname(当前)
        if 上一==当前:
            return None
        当前=上一

def 愈合模块回退(安装锚点:str,主目录:str|None=None,物化:bool=True)->dict:
    '维护扁平模块回退 $PYDSH_HOME/配置/node_modules。物化为 False 时只计算世代'
    if 主目录 is None:
        主目录=解析主目录()
    配置根=os.path.join(主目录,配置目录名)
    模块目录=os.path.join(配置根,'node_modules')
    if 物化:
        os.makedirs(模块目录,exist_ok=True)
    应用清单=json.loads(open(安装锚点,encoding='utf-8').read())
    链接={}
    声明者={}
    版本表={}
    if 应用清单.get('name') is not None:
        链接[应用清单['name']]=os.path.dirname(安装锚点)
        声明者[应用清单['name']]=安装锚点
        版本表[应用清单['name']]=应用清单.get('version')
    #从安装锚点按依赖和 peer 向外收集，访过的包名不再走。
    队列=[{'anchor':安装锚点,'manifest':应用清单}]
    while 队列:
        当前=队列.pop(0)
        依赖=list((当前['manifest'].get('dependencies') or {}).keys())+list((当前['manifest'].get('peerDependencies') or {}).keys())
        for 依赖名 in 依赖:
            if 依赖名 in 链接:
                continue
            目录=原生包目录(当前['anchor'],依赖名)
            if 目录 is None:
                continue
            链接[依赖名]=目录
            声明者[依赖名]=当前['anchor']
            清单路径=os.path.join(目录,'package.json')
            依赖清单=json.loads(open(清单路径,encoding='utf-8').read())
            版本表[依赖名]=依赖清单.get('version')
            队列.append({'anchor':清单路径,'manifest':依赖清单})

    #要物化时才把链接写进扁平 node_modules。
    if 物化:
        for 包名,目标 in 链接.items():
            链接路径=os.path.join(模块目录,包名)
            os.makedirs(os.path.dirname(链接路径),exist_ok=True)
            确保符号链接(链接路径,目标)

    #世代条目都标成安装级。
    条目=[]
    for 包名,目录 in 链接.items():
        条目.append({
            'name':包名,
            'packageDir':目录,
            'version':版本表.get(包名),
            'declarer':声明者[包名],
            'scope':'installation',
        })
    return {
        'profilesDir':配置根,
        'profileDir':None,
        'localPackageNames':[],
        'entries':条目,
    }

def 确保符号链接(链接:str,目标:str):
    '确保 link 是指向 target 的符号链接'
    if os.path.lexists(链接):
        if not os.path.islink(链接):
            raise 启动错误('dsh: 目标已存在且不是符号链接；请删掉后让 dsh 管理安装回退')
        if os.readlink(链接)==目标:
            return
        os.unlink(链接)
    try:
        os.symlink(目标,链接,target_is_directory=True)
    except FileExistsError:#创建时可能和另一次物化撞上
        if not (os.path.islink(链接) and os.readlink(链接)==目标):
            raise

def 读取落地包名(配置:dict)->list:
    '配置清单里已在 node_modules 落地的直接依赖名'
    清单路径=os.path.join(配置['dir'],'package.json')
    if not os.path.exists(清单路径):
        return []
    清单=json.loads(open(清单路径,encoding='utf-8').read())
    依赖包名=list((清单.get('dependencies') or {}).keys())+list((清单.get('peerDependencies') or {}).keys())
    return [包名 for 包名 in 依赖包名 if os.path.exists(os.path.join(配置['dir'],'node_modules',包名,'package.json'))]

def 依赖闭包(锚点列表:list,保留:set)->tuple:
    '从锚点做依赖与 peer 闭包；保留集里的名字不再展开'
    #先收下锚点自己；保留集里的名字不再展开。
    链接={}
    声明者={}
    版本表={}
    访过的包名=set(保留)
    for 锚点 in 锚点列表:
        清单=json.loads(open(锚点,encoding='utf-8').read())
        包名=清单.get('name')
        if not isinstance(包名,str):
            continue
        if 包名 not in 访过的包名:
            访过的包名.add(包名)
            链接[包名]=os.path.dirname(锚点)
            声明者[包名]=锚点
            版本表[包名]=清单.get('version')
        #再按依赖和 peer 向外走，没装上的跳过。
        队列=[{'anchor':锚点,'manifest':清单}]
        while 队列:
            当前=队列.pop(0)
            依赖=list((当前['manifest'].get('dependencies') or {}).keys())+list((当前['manifest'].get('peerDependencies') or {}).keys())
            for 依赖名 in 依赖:
                if 依赖名 in 访过的包名:
                    continue
                目录=原生包目录(当前['anchor'],依赖名)
                if 目录 is None:
                    continue
                访过的包名.add(依赖名)
                链接[依赖名]=目录
                清单路径=os.path.join(目录,'package.json')
                依赖清单=json.loads(open(清单路径,encoding='utf-8').read())
                声明者[依赖名]=当前['anchor']
                版本表[依赖名]=依赖清单.get('version')
                队列.append({'anchor':清单路径,'manifest':依赖清单})
    return 链接,声明者,版本表

def 链接配置根(配置:dict,配置根:str)->list:
    '活动配置 node_modules 里指向配置树与活动配置之外的目录链接'
    模块目录=os.path.join(配置['dir'],'node_modules')
    链接=模块符号链接(模块目录)
    if len(链接)==0:
        return []
    try:
        树=os.path.realpath(配置根)+os.sep
    except OSError as 错误:#尚未物化
        if getattr(错误,'errno',None)!=2:#不是缺失
            raise
        树=os.path.abspath(配置根)+os.sep
    排除=[树,os.path.realpath(配置['dir'])+os.sep]
    根表=[]
    for 链接路径 in 链接:
        try:
            真实=os.path.realpath(链接路径)
        except OSError as 错误:#断链
            if getattr(错误,'errno',None)==2:
                continue
            raise
        if any(真实+os.sep==前缀 or 真实.startswith(前缀) for 前缀 in 排除) or not os.path.isdir(真实):
            continue
        相对=os.path.relpath(链接路径,模块目录).replace(os.sep,'/')
        根表.append({'name':相对,'realPath':真实})
    根表.sort(key=lambda 项:项['name'])
    return 根表

def 创建配置解析世代(选项:dict)->dict:
    '不写模块解析文件，计算一代配置解析表。选项为 dict'
    #先算安装级条目，这一步不写盘。
    主目录=选项['home'] if 'home' in 选项 else None
    配置=选项.get('profile')
    安装=愈合模块回退(选项['installAnchor'],主目录,False)
    安装名=set(条['name'] for 条 in 安装['entries'])
    本地=[]
    链接根=[]
    配置条目=[]
    #有配置档时再补配置级闭包，并记下指到树外的链接。
    if isinstance(配置,dict):
        本地=读取落地包名(配置)
        锚点=[]
        for 组合包层 in 配置.get('layers') or []:
            if 组合包层['packageName'] not in 安装名:
                锚点.append(os.path.join(组合包层['packageDir'],'package.json'))
        链接,声明者,版本表=依赖闭包(锚点,安装名)
        for 组合包层 in 配置.get('layers') or []:
            链接.pop(组合包层['packageName'],None)
        for 包名,目录 in 链接.items():
            配置条目.append({
                'name':包名,
                'packageDir':目录,
                'version':版本表.get(包名),
                'declarer':声明者[包名],
                'scope':'profile',
            })
        链接根=链接配置根(配置,安装['profilesDir'])
    #合并后记下重算输入，供之后刷新。
    安装['localPackageNames']=本地
    安装['linkedRoots']=链接根
    安装['entries']=list(安装['entries'])+配置条目
    安装['profileDir']=配置['dir'] if isinstance(配置,dict) else None
    安装['_source']={'installAnchor':选项['installAnchor'],'home':主目录,'profileDir':安装['profileDir']}
    return 安装

def 愈合隔离配置模块回退(选项:dict):
    '应用自有配置：从安装与所选组合包供给文件系统包，不写共享主目录。选项为 dict'
    安装世代=愈合模块回退(选项['installAnchor'],None,False)
    安装链接={条['name']:条['packageDir'] for 条 in 安装世代['entries']}
    安装名=set(安装链接.keys())
    配置=选项['profile']
    配置模块=os.path.join(配置['dir'],'node_modules')
    拥有模块=os.path.join(配置['dir'],'.pydsh-module-fallback','node_modules')
    os.makedirs(配置模块,exist_ok=True)
    os.makedirs(拥有模块,exist_ok=True)
    链接=dict(安装链接)
    for 组合包层 in 配置.get('layers') or []:
        包名=组合包层['packageName']
        if 包名 in 安装名:
            continue
        链接[包名]=组合包层['packageDir']
    for 包名,目标 in 链接.items():
        拥有链接=os.path.join(拥有模块,包名)
        os.makedirs(os.path.dirname(拥有链接),exist_ok=True)
        确保符号链接(拥有链接,目标)
        投影=os.path.join(配置模块,包名)
        os.makedirs(os.path.dirname(投影),exist_ok=True)
        if not os.path.lexists(投影):#不替换已经在的 pnpm 链接
            确保符号链接(投影,拥有链接)

def 模块符号链接(模块目录:str)->list:
    'node_modules 顶层与作用域下的符号链接'
    链接=[]
    if not os.path.exists(模块目录):
        return 链接
    for 条目名 in os.listdir(模块目录):
        路径=os.path.join(模块目录,条目名)
        if os.path.islink(路径):
            链接.append(路径)
        elif 条目名.startswith('@') and os.path.isdir(路径) and not os.path.islink(路径):#作用域目录
            for 子 in os.listdir(路径):
                子路径=os.path.join(路径,子)
                if os.path.islink(子路径):
                    链接.append(子路径)
    return 链接

def 指向内部(链接:str,根:str)->bool:
    '符号链接目标目录是否为根或落在根下'
    try:
        目标=os.path.normpath(os.path.join(os.path.dirname(链接),os.readlink(链接)))
        父=os.path.realpath(os.path.dirname(目标))
        根路径=os.path.realpath(根)
        return 父==根路径 or 父.startswith(根路径+os.sep)
    except OSError as 错误:
        if getattr(错误,'errno',None)==2:#缺失就不是这次启动拥有的投影
            return False
        raise

def 拆开配置模块回退(配置目录:str):
    '拆掉配置 node_modules 里指向 .pydsh-module-fallback 的投影，再删掉该目录'
    拥有=os.path.join(配置目录,'.pydsh-module-fallback')
    if not os.path.exists(拥有):
        return
    拥有模块=os.path.join(拥有,'node_modules')
    for 链接 in 模块符号链接(os.path.join(配置目录,'node_modules')):
        if 指向内部(链接,拥有模块):
            os.unlink(链接)
    shutil.rmtree(拥有,ignore_errors=True)
