'从配置档读出补丁层：组合包层与用户补丁合成一份已加载配置，再汇总成有序补丁'
from __future__ import annotations
import os,json
from ....工具.主目录路径 import 解析主目录
from ..异常 import 启动错误
from ....基础设施.通用工具 import 紧凑json编码
from ..装配.补丁 import 加载覆盖补丁 as 加载覆盖,加载可选补丁
from .目录与清单 import (
    配置模板,初始化配置档,规范化随附配置,读取配置清单,解析配置目录,配置补丁路径,丢掉退役组合包,
)
from .组合包 import 组合包补丁路径,解析组合包目录
from .模块回退 import 拆开配置模块回退

__all__=['加载配置档','加载配置目录','读取配置档补丁']

def 加载配置档(二进制名:str,名:str,安装锚点:str,主目录:str|None=None,选项:dict|None=None)->dict:
    '加载一个配置：解析每个组合包层并解析用户补丁'
    if 主目录 is None:
        主目录=解析主目录()
    if 选项 is None:
        选项={}
    目录=解析配置目录(名,主目录)
    if not os.path.exists(os.path.join(目录,'package.json')):
        if 名 not in 配置模板:
            raise 启动错误(二进制名+': 配置档 '+紧凑json编码(名)+" 不存在；请用 'dsh plugin --profile "+名+" add <package>' 创建")
        模板=配置模板[名]
        初始化配置档(目录,模板['bundles'])
    拆开配置模块回退(目录)
    规范化随附配置(名,目录,读取配置清单(二进制名,目录))
    加载结果=加载配置目录(二进制名,目录,安装锚点,选项)
    加载结果['name']=名
    return 加载结果

def 加载配置目录(二进制名:str,目录:str,安装锚点:str,选项:dict|None=None)->dict:
    '加载已经初始化的配置目录，不经共享主目录解析。不可读组合包记入 skippedBundles'
    if 选项 is None:
        选项={}
    清单=丢掉退役组合包(目录,读取配置清单(二进制名,目录))
    配置段=((清单.get('dsh') or {}).get('profile') or {})
    组合包列表=配置段.get('bundles') or []
    层列表=[]
    跳过=[]
    for 包名 in 组合包列表:
        try:#一层失败不中断其余组合包
            包目录=解析组合包目录(二进制名,包名,安装锚点,目录)
            包清单=json.loads(open(os.path.join(包目录,'package.json'),encoding='utf-8').read())
            组合包=((包清单.get('dsh') or {}).get('bundle'))
            if not isinstance(组合包,dict):
                raise 启动错误(二进制名+': 配置档组合包 '+紧凑json编码(包名)+' 的 package.json 未声明 dsh.bundle')
            补丁路径表=组合包补丁路径(包目录,组合包)
            补丁=[]
            for 补丁路径 in 补丁路径表:
                补丁.extend(加载覆盖(二进制名,补丁路径))
            层列表.append({'packageName':包名,'packageDir':包目录,'patchPath':补丁路径表[0] if 补丁路径表 else None,'patchPaths':补丁路径表,'patches':补丁})
        except Exception as 错误:
            跳过.append({'packageName':包名,'reason':str(错误)})
    补丁路径=配置补丁路径(目录)#用户补丁，yml 或同名 json
    用户层=选项.get('userLayer',True)
    补丁=加载覆盖(二进制名,补丁路径) if 用户层 and os.path.exists(补丁路径) else []
    return {'name':os.path.basename(目录),'dir':目录,'layers':层列表,'patchPath':补丁路径,'patches':补丁,'skippedBundles':跳过}

def 读取配置档补丁(二进制名:str,上下文:dict,初始配置:dict|None=None)->list:
    """读取当前组合包与用户层，并叠上启动时覆盖。
    上下文为 dict"""
    if 初始配置 is None:
        配置=加载配置目录(二进制名,上下文['dir'],上下文['installAnchor'],{'userLayer':False})
    else:
        配置=初始配置
    补丁=[]
    for 组合包层 in 配置['layers']:
        补丁.extend(组合包层['patches'])
    if 初始配置 is not None:
        补丁.extend(初始配置['patches'])
    else:
        用户=加载可选补丁(二进制名,上下文['patchPath'])
        if 用户 is not None:
            补丁.extend(用户)
    主目录补丁=加载可选补丁(二进制名,配置补丁路径(上下文['home']))#主目录层，yml 或同名 json
    if 主目录补丁 is not None:
        补丁.extend(主目录补丁)
    补丁.extend(上下文['overlays'] if 'overlays' in 上下文 else [])
    return 补丁
