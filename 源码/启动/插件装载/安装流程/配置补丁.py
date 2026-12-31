'配置档补丁的读取与调和'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import copy
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ...app启动 import 加载配置目录,加载可选补丁,未激活条目,激活诊断,应用数据补丁
lazy from ...app启动 import 配置补丁路径
lazy from ..异常 import 注册表错误
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[]

class 配置补丁工具:
    '配置档补丁的展平与读取'
    @staticmethod
    def 展平配置行(配置行表:list)->list:
        '只展平配置档补丁组合器可寻址的组'
        结果=[]
        for 配置行 in 配置行表:
            结果.append(配置行)
            if 配置行.get('group') and isinstance(配置行.get('config'),list):
                结果.extend(配置补丁工具.展平配置行(配置行['config']))
        return 结果

    @staticmethod
    def 读取配置补丁(二进制名:str,配置档:dict,初始配置:dict|None=None)->list:
        '读当前组合包与用户层并叠启动时 overlay'
        if 初始配置 is not None:
            配置=初始配置
        else:
            配置=加载配置目录(二进制名,配置档['dir'],配置档['installAnchor'],{'userLayer':False})
        层补丁=[]
        for 配置层 in 配置.get('layers') or []:
            层补丁.extend(配置层.get('patches') or [])
        用户补丁=配置.get('patches') if 初始配置 is not None else (加载可选补丁(二进制名,配置档['patchPath']) or [])
        主目录补丁=加载可选补丁(二进制名,配置补丁路径(配置档['home'])) or []#主目录层，yml 或同名 json
        补丁=copy.deepcopy(层补丁+用户补丁+主目录补丁+list(配置档.get('overlays') or []))#脱离来源，避免改到已加载配置
        return 补丁

