'配置档里已装的依赖与组合包：读、写、对账，以及恢复前的重置'
from __future__ import annotations
import os
from ....基础设施.通用工具 import 当前毫秒
from .目录与清单 import 配置补丁路径,读取配置清单,写配置清单
from .组合包 import 解析组合包目录

__all__=['读取已装依赖','写入配置组合包','对账组合包','重置配置档']#仅中文公开名

def 可选清单(二进制名:str,包目录:str)->dict|None:
    '读清单；失败当缺失'
    try:
        return 读取配置清单(二进制名,包目录)
    except Exception:
        return None

def 组合包清单(位置:dict,名:str)->dict|None:
    """用与配置加载相同的安装优先序解析激活元数据。
    位置为 dict"""
    try:
        包目录=解析组合包目录(位置['binName'],名,位置['installAnchor'],位置['profileDir'])
    except Exception:
        return None
    return 可选清单(位置['binName'],包目录)

def 读取已装依赖(位置:dict)->dict:
    """读已装版本与组合包声明。
    位置为 dict"""
    清单=读取配置清单(位置['binName'],位置['profileDir'])
    组合包=((清单.get('dsh') or {}).get('profile') or {}).get('bundles') or []
    依赖表=[]
    for 依赖名,规格 in (清单.get('dependencies') or {}).items():
        装上的清单=可选清单(位置['binName'],os.path.join(位置['profileDir'],'node_modules',依赖名))
        版本=装上的清单['version'] if 装上的清单 is not None and isinstance(装上的清单.get('version'),str) else 规格
        包清单=组合包清单(位置,依赖名)
        是组合包=包清单 is not None and ((包清单.get('dsh') or {}).get('bundle') or {}).get('patch') is not None
        依赖表.append({'name':依赖名,'version':版本,'bundle':是组合包,'enabled':依赖名 in 组合包})
    return {'manifest':清单,'dependencies':依赖表}

def 写入配置组合包(配置目录:str,清单:dict,组合包列表:list)->dict:
    '写组合包列表同时保留其余元数据'
    更新=dict(清单)
    dsh=dict(清单.get('dsh') or {})
    配置=dict(dsh.get('profile') or {})
    配置['bundles']=list(组合包列表)
    dsh['profile']=配置
    更新['dsh']=dsh
    写配置清单(配置目录,更新)
    return 更新

def 对账组合包(选项:dict)->dict:
    """成功包管理器操作后对账已装组合包声明。
    选项为 dict"""
    之后=读取已装依赖(选项)
    前名=set(依赖['name'] for 依赖 in 选项['before']['dependencies'])
    后名=set(依赖['name'] for 依赖 in 之后['dependencies'])
    组合包名=set(依赖['name'] for 依赖 in 之后['dependencies'] if 依赖['bundle'])
    if 选项.get('preserveDisabled'):
        禁用=set(依赖['name'] for 依赖 in 选项['before']['dependencies'] if 依赖['bundle'] and not 依赖['enabled'])
    else:
        禁用=set()
    先前=((之后['manifest'].get('dsh') or {}).get('profile') or {}).get('bundles') or []
    #不在前后依赖里的名字是模板项，留着；仍是组合包的也留着。
    组合包=[包名 for 包名 in 先前 if not (包名 in 前名 or 包名 in 后名) or 包名 in 组合包名]
    for 依赖 in 之后['dependencies']:
        if 依赖['bundle'] and 依赖['name'] not in 禁用 and 依赖['name'] not in 组合包:
            组合包.append(依赖['name'])
    变更=组合包!=先前
    清单=写入配置组合包(选项['profileDir'],之后['manifest'],组合包) if 变更 else 之后['manifest']
    依赖表=[{**依赖,'enabled':依赖['name'] in 组合包} for 依赖 in 之后['dependencies']]
    新普通=[依赖['name'] for 依赖 in 之后['dependencies'] if not 依赖['bundle'] and 依赖['name'] not in 前名]
    return {'plugins':{'manifest':清单,'dependencies':依赖表},'addedPlainDependencies':新普通}

def 重置配置档(二进制名:str,配置目录:str,组合包列表:list)->str|None:
    '备份配置档补丁并只保留调用方的恢复组合包'
    清单路径=os.path.join(配置目录,'package.json')
    清单=读取配置清单(二进制名,配置目录) if os.path.exists(清单路径) else None
    补丁路径=配置补丁路径(配置目录)#用户补丁，yml 或同名 json
    备份基=f'{补丁路径}.bak-{当前毫秒()}'
    备份路径=备份基
    序号=0
    while os.path.exists(备份路径):
        序号+=1
        备份路径=f'{备份基}-{序号}'
    try:
        os.rename(补丁路径,备份路径)
    except FileNotFoundError:
        备份路径=None
    if 清单 is not None:
        写入配置组合包(配置目录,清单,组合包列表)
    return 备份路径
