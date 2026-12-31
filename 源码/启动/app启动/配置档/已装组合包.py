'配置档里已装的依赖与组合包：读、写、对账，以及恢复前的重置'
from __future__ import annotations
lazy import os
lazy import importlib.metadata as 元数据
lazy from ....基础设施.通用工具 import 当前毫秒
lazy from .目录与清单 import 配置补丁路径,读取配置清单,写配置清单,配置档清单
lazy from .组合包 import 解析组合包目录,读取组合包补丁声明
lazy from .模块回退 import venv模块目录,配置档venv,模块所属发行版,发行版目录

__all__=['读取已装依赖','写入配置组合包','对账组合包','重置配置档']#仅中文公开名

################################ 读 ################################

def 已装版本(配置目录:str,发行名:str)->str|None:
    '配置档 venv 里这个发行版已装的版本。没装则没有'
    目录=发行版目录(venv模块目录(配置档venv(配置目录)),发行名)
    if 目录 is None:
        return None
    return 元数据.PathDistribution(目录).version

def 读取已装依赖(位置:dict)->dict:
    """读已装版本与组合包声明。组合包按导入名判定。
    位置为 dict"""
    清单=读取配置清单(位置['binName'],位置['profileDir'])
    依赖表=[]
    for 发行名,规格 in 清单.依赖.items():
        版本=已装版本(位置['profileDir'],发行名)
        组合=False
        try:
            包目录=解析组合包目录(位置['binName'],发行名,位置['installAnchor'],位置['profileDir'])
            组合=读取组合包补丁声明(包目录,发行名) is not None
        except Exception:
            组合=False
        依赖表.append({'name':发行名,'version':版本 if 版本 is not None else 规格,'bundle':组合,'enabled':发行名 in 清单.组合包})
    return {'manifest':清单,'dependencies':依赖表}

################################ 写 ################################

def 写入配置组合包(配置目录:str,清单:配置档清单,组合包列表:list)->配置档清单:
    '写组合包列表同时保留其余元数据'
    更新=清单.带组合包(组合包列表)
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
    先前=之后['manifest'].组合包
    #不在前后依赖里的名字是模板项，留着；仍是组合包的也留着。
    组合包=[包名 for 包名 in 先前 if not (包名 in 前名 or 包名 in 后名) or 包名 in 组合包名]
    for 依赖 in 之后['dependencies']:
        if 依赖['bundle'] and 依赖['name'] not in 禁用 and 依赖['name'] not in 组合包:
            组合包.append(依赖['name'])
    变更=组合包!=list(先前)
    清单=写入配置组合包(选项['profileDir'],之后['manifest'],组合包) if 变更 else 之后['manifest']
    依赖表=[{**依赖,'enabled':依赖['name'] in 组合包} for 依赖 in 之后['dependencies']]
    新普通=[依赖['name'] for 依赖 in 之后['dependencies'] if not 依赖['bundle'] and 依赖['name'] not in 前名]
    return {'plugins':{'manifest':清单,'dependencies':依赖表},'addedPlainDependencies':新普通}

def 重置配置档(二进制名:str,配置目录:str,组合包列表:list)->str|None:
    '备份配置档补丁并只保留调用方的恢复组合包'
    清单路径=os.path.join(配置目录,'pyproject.toml')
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
