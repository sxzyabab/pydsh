'配置档本身：目录名、模板、清单读写，以及随附配置的规范化'
from __future__ import annotations
import os,json
from ....依赖.include import 同名配置路径
from ....基础设施.通用工具 import 紧凑json编码
from ....工具.主目录路径 import 解析主目录
from ....工具.官方组合包 import (
    配置档模板表 as 配置模板,
    安装持有配置档元组 as 安装拥有元组,
    默认配置档组合包 as 默认组合包,
    可选组合包,
    退役组合包,
)#组合包名的唯一定义处在 工具.官方组合包
from ..异常 import 启动错误

__all__=[#仅中文公开名
    '配置目录名','配置文件名','配置文件路径','配置补丁文件名','配置补丁路径','配置模板','默认组合包','可选组合包',
    '解析配置目录','初始化配置档','读取配置清单','写配置清单','规范化随附配置','丢掉退役组合包',
]

配置目录名='配置'
配置文件名='cordis.yml'#入口配置。同名 json 是 cordis.json
配置补丁文件名='cordis.patch.yml'#用户补丁。同名 json 是 cordis.patch.json

def 配置文件路径(目录:str)->str:
    '入口配置。cordis.yml 与 cordis.json 是同一个名字'
    return 同名配置路径(目录,配置文件名)

def 配置补丁路径(目录:str)->str:
    '用户补丁。cordis.patch.yml 与 cordis.patch.json 是同一个名字'
    return 同名配置路径(目录,配置补丁文件名)

配置补丁模板='''# Your patch layer for this dsh profile, applied after every bundle layer:
# a top-level YAML array of loader patch entries (id-targeted config
# overrides, disables, and insert lists; `!!js` expressions allowed).
[]
'''
配置工作区='''packages:
  - .

nodeLinker: hoisted
autoInstallPeers: false
'''#pnpm 工作区

def 解析配置目录(名:str,主目录:str|None=None)->str:
    '在 Harness 主目录下解析一个配置的目录'
    if 主目录 is None:
        主目录=解析主目录()
    if 名=='' or '/' in 名 or '\\' in 名 or 名 in ('.','..','node_modules'):
        raise 启动错误('dsh: 非法配置档名 '+紧凑json编码(名))
    return os.path.join(主目录,配置目录名,名)

def 初始化配置档(目录:str,组合包列表:list):
    '初始化一个配置目录'
    os.makedirs(目录,exist_ok=True)
    清单路径=os.path.join(目录,'package.json')
    if not os.path.exists(清单路径):
        清单={
            'name':'dsh-profile-'+os.path.basename(目录),
            'private':True,
            'dependencies':{},
            'dsh':{'profile':{'bundles':list(组合包列表)}},
        }
        文件=open(清单路径,'w',encoding='utf-8')
        try:
            文件.write(json.dumps(清单,ensure_ascii=False,indent=2)+'\n')
        finally:
            文件.close()
    补丁路径=配置补丁路径(目录)#已有 yml 或同名 json 就不再建
    if not os.path.exists(补丁路径):
        文件=open(补丁路径,'w',encoding='utf-8')
        try:
            文件.write(配置补丁模板)
        finally:
            文件.close()
    工作区=os.path.join(目录,'pnpm-workspace.yaml')
    if not os.path.exists(工作区):
        文件=open(工作区,'w',encoding='utf-8')
        try:
            文件.write(配置工作区)
        finally:
            文件.close()

def 读取配置清单(二进制名:str,目录:str)->dict:
    '读一个配置的清单'
    路径=os.path.join(目录,'package.json')
    try:
        文件=open(路径,'r',encoding='utf-8')
        try:
            原文=文件.read()
        finally:
            文件.close()
    except OSError as 错误:
        raise 启动错误(f'{二进制名}: 读取配置档清单失败: {错误}')
    解析=json.loads(原文)
    if not isinstance(解析,dict) or 解析 is None:
        raise 启动错误(二进制名+': 配置档清单必须是 JSON 对象')
    return 解析

def 写配置清单(目录:str,清单:dict):
    '把配置清单写回'
    文件=open(os.path.join(目录,'package.json'),'w',encoding='utf-8')
    try:
        文件.write(json.dumps(清单,ensure_ascii=False,indent=2)+'\n')
    finally:
        文件.close()

def 同组合包(左:list,右:list)->bool:
    '两个组合包列表是否同值同序'
    return list(左)==list(右)

def 丢掉退役组合包(目录:str,清单:dict)->dict:
    '清单列了退役组合包才写回'
    组合包=list(((清单.get('dsh') or {}).get('profile') or {}).get('bundles') or [])
    留下=[组合包名 for 组合包名 in 组合包 if 组合包名 not in 退役组合包]
    if len(留下)==len(组合包):
        return 清单
    规范化=dict(清单)
    dsh=dict(清单.get('dsh') or {})
    配置=dict(dsh.get('profile') or {})
    配置['bundles']=留下
    dsh['profile']=配置
    规范化['dsh']=dsh
    写配置清单(目录,规范化)
    return 规范化

def 规范化随附配置(名:str,目录:str,清单:dict)->dict:
    '把恰好是安装拥有的组合包元组规范化到其随附模板'
    拥有=安装拥有元组.get(名)
    当前=配置模板.get(名)
    组合包=((清单.get('dsh') or {}).get('profile') or {}).get('bundles')
    if 当前 is None or 组合包 is None:
        return 清单
    是退役元组=拥有 is not None and 同组合包(组合包,拥有)#旧安装元组
    if 是退役元组 is False:
        return 清单
    规范化=dict(清单)
    dsh=dict(清单.get('dsh') or {})
    配置=dict(dsh.get('profile') or {})
    配置['bundles']=list(当前['bundles'])
    dsh['profile']=配置
    规范化['dsh']=dsh
    写配置清单(目录,规范化)
    return 规范化
