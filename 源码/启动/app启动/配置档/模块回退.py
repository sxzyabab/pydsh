'配置档的模块回退：配置档自带 venv 的 site-packages、按导入名建表与解析世代'
from __future__ import annotations
lazy import os,sys,re
lazy import importlib.metadata as 元数据
lazy from ....工具.主目录路径 import 主目录路径工具
lazy from ..异常 import 启动错误
lazy from .目录与清单 import 配置目录名,读取配置清单

__all__=[#仅中文公开名
    '愈合模块回退','创建配置解析世代','愈合隔离配置模块回退','拆开配置模块回退',
    '读取落地包名','链接配置根','原生包目录','配置档venv','venv模块目录','模块所属发行版','发行版模块名表',
    '安装级模块目录','解析优先序','装上配置档路径','摘掉配置档路径','是库目录',
]

虚拟环境目录名='.venv'
要求名形态=re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)',re.ASCII)

################################ 配置档 venv 位置 ################################

def 配置档venv(配置档目录:str)->str:
    '配置档自己的虚拟环境目录，与上游 <profile>/node_modules 对称'
    return os.path.join(配置档目录,虚拟环境目录名)

def venv模块目录(虚拟环境:str)->str:
    '虚拟环境里的库目录。Windows 在 Lib；其余先找版本化的 site-packages，再找 dist-packages'
    if os.name=='nt':
        return os.path.join(虚拟环境,'Lib','site-packages')
    主,次=sys.version_info.major,sys.version_info.minor
    版本目录=os.path.join(虚拟环境,'lib','python'+str(主)+'.'+str(次))
    候选=(
        os.path.join(版本目录,'site-packages'),
        os.path.join(版本目录,'dist-packages'),
        os.path.join(虚拟环境,'lib','python'+str(主),'dist-packages'),
    )
    for 路径 in 候选:
        if os.path.isdir(路径):
            return 路径
    return 候选[0]

################################ 导入名与发行版的对应 ################################

def 规范包名(名:str)->str:
    '按 PEP 503 折叠发行名：小写，连续的 -_. 折成一个 -'
    return re.sub(r'[-_.]+','-',名.lower())

def 发行版模块名表(发行版:object)->tuple:
    '一个发行版提供的顶层导入名。先读 top_level.txt，没有再按 RECORD 顶层目录推'
    顶层=发行版.read_text('top_level.txt')
    if isinstance(顶层,str):
        名单=tuple(项.strip() for 项 in 顶层.split('\n') if 项.strip()!='')
        if len(名单)>0:
            return 名单
    名单=[]
    见过的=set()
    for 文件 in 发行版.files or []:
        分段=str(文件).split('/')
        if len(分段)<2:
            continue
        首段=分段[0]
        if 首段=='..' or 首段=='' or 首段 in 见过的:
            continue
        if 首段.endswith('.dist-info') or 首段.endswith('.data'):
            continue
        if len(分段)==2 and not 首段.endswith('.py'):
            continue
        见过.add(首段)
        名单.append(首段[:-3] if 首段.endswith('.py') else 首段)
    return tuple(名单)

def 模块所属发行版(模块名:str,模块目录:str)->str|None:
    '按顶层导入名找出提供它的发行版目录。导入名与发行名不必相同'
    顶层=模块名.split('.')[0]
    if not os.path.isdir(模块目录):
        return None
    try:
        发行版表=list(元数据.distributions(path=[模块目录]))
    except Exception as 错误:
        raise 启动错误('配置档模块回退: 无法读取 site-packages：'+str(错误))
    for 发行版 in 发行版表:
        if 顶层 in 发行版模块名表(发行版):
            return str(发行版._path)
    return None

def 原生包目录(父路径:str,包名:str)->str|None:
    '在给定 site-packages 里按导入名找提供它的发行版目录。没装则没有'
    return 模块所属发行版(包名,父路径)

################################ 安装级目录 ################################

def 是库目录(路径:str)->bool:
    '一个目录是否像解释器的第三方库目录。dist-packages 是 Debian 系的等价物'
    基名=os.path.basename(os.path.normpath(路径))
    return 基名 in ('site-packages','dist-packages')

def 安装级模块目录()->list:
    '跑 pydsh 的解释器自己的库目录，按 sys.path 顺序。安装级优先于配置档'
    return [目录 for 目录 in sys.path if os.path.isdir(目录) and 是库目录(目录)]

def 解析优先序(配置目录:str)->list:
    '组合包与模块的解析顺序：安装级库目录在前，配置档 venv 在后'
    顺序=list(安装级模块目录())
    配置模块=venv模块目录(配置档venv(配置目录))
    if os.path.isdir(配置模块) and 配置模块 not in 顺序:
        顺序.append(配置模块)
    return 顺序

def 装上配置档路径(配置目录:str)->bool:
    '把配置档 venv 的库目录挂到 sys.path 末尾。已经挂上或目录不存在时返回 False'
    配置模块=venv模块目录(配置档venv(配置目录))
    if not os.path.isdir(配置模块):
        return False
    if 配置模块 in sys.path:
        return False
    sys.path.append(配置模块)
    return True

def 摘掉配置档路径(配置目录:str)->bool:
    '把配置档 venv 的库目录从 sys.path 摘掉。本来没有时返回 False'
    配置模块=venv模块目录(配置档venv(配置目录))
    if 配置模块 not in sys.path:
        return False
    sys.path.remove(配置模块)
    return True

################################ 依赖闭包 ################################

def 读发行版(目录:str)->dict:
    '读一个已装发行版的名称、版本与它声明的依赖发行名'
    发行版=元数据.PathDistribution(目录)
    名称=发行版.metadata['Name']
    if not isinstance(名称,str) or 名称.strip()=='':
        raise 启动错误('配置档模块回退: 发行版缺少 Name：'+目录)
    要求=[]
    for 一条 in 发行版.requires or []:
        if not isinstance(一条,str):
            continue
        匹配=要求名形态.match(一条)
        if 匹配 is None:
            continue
        要求.append(匹配.group(1))
    return {'name':名称,'version':发行版.version,'requires':要求,'dir':目录}

def 发行版目录(模块目录:str,发行名:str)->str|None:
    '在给定 site-packages 里按发行名找发行版目录'
    if not os.path.isdir(模块目录):
        return None
    目标=规范包名(发行名)
    for 发行版 in 元数据.distributions(path=[模块目录]):
        名称=发行版.metadata['Name']
        if isinstance(名称,str) and 规范包名(名称)==目标:
            return str(发行版._path)
    return None

def 依赖闭包(锚点列表:list,保留:set)->tuple:
    '从锚点按依赖发行名做闭包。保留集里的规范发行名不再展开'
    链接={}
    声明者={}
    版本表={}
    访过的包名=set(保留)
    队列=list(锚点列表)
    while 队列:
        当前=队列.pop(0)
        清单=读发行版(当前)
        规范=规范包名(清单['name'])
        if 规范 in 访过的包名:
            continue
        访过的包名.add(规范)
        链接[清单['name']]=清单['dir']
        声明者[清单['name']]=当前
        版本表[清单['name']]=清单['version']
        模块目录=os.path.dirname(清单['dir'])
        for 要求名 in 清单['requires']:
            目录=发行版目录(模块目录,要求名)
            if 目录 is not None:
                队列.append(目录)
    return 链接,声明者,版本表

################################ 世代 ################################

def _收条目(模块目录:str,范围:str,跳过名:set)->list:
    '把一个 site-packages 里的发行版展开成按导入名索引的条目'
    条目=[]
    if not os.path.isdir(模块目录):
        return 条目
    for 发行版 in 元数据.distributions(path=[模块目录]):
        名称=发行版.metadata['Name']
        if not isinstance(名称,str) or 名称.strip()=='':
            continue
        声明者=os.path.join(模块目录,'__pydsh_'+范围+'__.py')
        for 模块名 in 发行版模块名表(发行版):
            if 模块名 in 跳过名:
                continue
            条目.append({
                'name':模块名,
                'packageDir':str(发行版._path),
                'version':发行版.version,
                'declarer':声明者,
                'scope':范围,
                'distribution':名称,
            })
    return 条目

def 愈合模块回退(安装锚点:str,主目录:str|None=None,物化:bool=True)->dict:
    '计算安装级条目：跑 pydsh 的解释器 site-packages 里的发行版，按导入名展开'
    if 主目录 is None:
        主目录=主目录路径工具.解析主目录()
    配置根=os.path.join(主目录,配置目录名)
    if 物化:
        os.makedirs(配置根,exist_ok=True)
    条目=[]
    见过=set()
    for 目录 in 安装级模块目录():
        for 条 in _收条目(目录,'installation',见过):
            见过.add(条['name'])
            条目.append(条)
    return {
        'profilesDir':配置根,
        'profileDir':None,
        'localPackageNames':[],
        'moduleDir':None,
        'entries':条目,
    }

def 创建配置解析世代(选项:dict)->dict:
    '计算一代配置解析表：安装级条目加配置档 venv 里的条目。选项为 dict'
    主目录=选项['home'] if 'home' in 选项 else None
    配置=选项.get('profile')
    安装=愈合模块回退(选项['installAnchor'],主目录,False)
    安装名=set(条['name'] for 条 in 安装['entries'])
    本地=[]
    配置条目=[]
    if isinstance(配置,dict):
        本地=读取落地包名(配置)
        模块目录=venv模块目录(配置档venv(配置['dir']))
        配置条目=_收条目(模块目录,'profile',安装名)
    安装['localPackageNames']=本地
    安装['linkedRoots']=链接配置根(配置,安装['profilesDir']) if isinstance(配置,dict) else []
    安装['entries']=list(安装['entries'])+配置条目
    安装['searchDirs']=解析优先序(配置['dir']) if isinstance(配置,dict) else 安装级模块目录()
    安装['profileDir']=配置['dir'] if isinstance(配置,dict) else None
    安装['_source']={'installAnchor':选项['installAnchor'],'home':主目录,'profileDir':安装['profileDir']}
    return 安装

################################ 落地包与隔离 ################################

def 读取落地包名(配置:dict)->list:
    '配置档清单里已在 venv 落地的直接依赖名'
    模块目录=venv模块目录(配置档venv(配置['dir']))
    if not os.path.isdir(模块目录):
        return []
    清单路径=os.path.join(配置['dir'],'pyproject.toml')
    if not os.path.exists(清单路径):
        return []
    清单=读取配置清单('pydsh',配置['dir'])
    落地=[]
    for 包名 in 清单.依赖:
        if 发行版目录(模块目录,包名) is not None:
            落地.append(包名)
    return 落地

def 链接配置根(配置:dict,配置根:str)->list:
    '配置档 venv 的 site-packages 里指向配置树与配置档之外的目录链接'
    模块目录=venv模块目录(配置档venv(配置['dir']))
    if not os.path.isdir(模块目录):
        return []
    try:
        树=os.path.realpath(配置根)+os.sep
    except OSError:
        树=os.path.abspath(配置根)+os.sep
    排除=[树,os.path.realpath(配置['dir'])+os.sep]
    根表=[]
    for 条目名 in os.listdir(模块目录):
        链接路径=os.path.join(模块目录,条目名)
        if not os.path.islink(链接路径):
            continue
        try:
            真实=os.path.realpath(链接路径)
        except OSError as 错误:
            if getattr(错误,'errno',None)==2:
                continue
            raise
        if any(真实+os.sep==前缀 or 真实.startswith(前缀) for 前缀 in 排除) or not os.path.isdir(真实):
            continue
        根表.append({'name':条目名,'realPath':真实})
    根表.sort(key=lambda 项:项['name'])
    return 根表

def 愈合隔离配置模块回退(选项:dict):
    '应用自有配置：确保配置档 venv 的 site-packages 存在。选项为 dict'
    配置=选项['profile']
    模块目录=venv模块目录(配置档venv(配置['dir']))
    os.makedirs(模块目录,exist_ok=True)

def 拆开配置模块回退(配置目录:str):
    '拆掉旧布局留下的 .pydsh-module-fallback 目录'
    import shutil
    拥有=os.path.join(配置目录,'.pydsh-module-fallback')
    if os.path.exists(拥有):
        shutil.rmtree(拥有,ignore_errors=True)
