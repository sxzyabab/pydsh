'配置档模式生成：组合诊断、运行时解析与无启动发现'
from __future__ import annotations
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ..配置档.目录与清单 import 读取配置清单
lazy from ..配置档.组合包 import 组合条目
lazy from ..配置档.模块回退 import 创建配置解析世代
lazy from .模式收集 import 收集配置模式
lazy from .模式识别 import 是否pydantic模式,装载器表达式模式
lazy from .模式投影 import 创建配置投影器
lazy from . import (
    模式识别,
    模式工具,
    模式投影,
    模式文档,
    模式pydantic,
)

__all__=['生成配置模式','跳过的配置组合包','是否pydantic模式','创建配置投影器','装载器表达式模式']


def 跳过的配置组合包(配置档:dict|None,清单:dict|None)->set:
    '选出未产出加载层的组合包名'
    配置段=((清单 or {}).get('dsh') or {}).get('profile') or {}
    选中组合包名=配置段.get('bundles') or []
    加载过的包名=set(配置层['packageName'] for 配置层 in (配置档 or {}).get('layers') or [])
    return set(包名 for 包名 in 选中组合包名 if 包名 not in 加载过的包名)


def 生成配置模式(二进制名:str,配置档:dict,各层:list,安装锚点:str)->dict:
    '为已准备配置档的有序补丁层生成 JSON Schema，不挂载插件、不求值表达式'
    诊断=[]
    清单=读取配置清单(二进制名,配置档['dir'])
    for 包名 in 跳过的配置组合包(配置档,清单):
        诊断.append({
            'level':'error',
            'message':'无法加载所选配置档组合包 '+紧凑json编码(包名)+'；请修复或移除其组合包选择。',
        })
    def 记警告(消息:str):
        '组合警告'
        诊断.append({'level':'warning','message':消息})
    条目=组合条目(各层,记警告)
    解析=创建配置解析世代({'installAnchor':安装锚点})
    return 收集配置模式(配置档,条目,解析,诊断)
