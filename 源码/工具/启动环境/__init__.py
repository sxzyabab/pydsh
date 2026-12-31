'启动环境分三层：进程、项目环境、用户环境。查找键在 Windows 上按大写折叠。快照建好后不再改'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from ...基础设施.通用工具 import 重载运算符
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=[
    '来源_进程','来源_项目环境','来源_用户环境','来源顺序','启动环境键',
    '启动环境工具','环境层','启动环境快照',
]

来源_进程='process'
来源_项目环境='project-env'
来源_用户环境='user-env'
来源顺序=(来源_进程,来源_项目环境,来源_用户环境)
启动环境键='launchEnvironment'

class 启动环境工具:
    '启动环境的查找键、快照创建、上下文读取与 ssh 判定'

    @staticmethod
    def 查找键(名称:str)->str:
        '变量名在表里的键。Windows 不分大小写，其余平台按原文'
        if os.name=='nt':
            return 名称.upper()
        return 名称

    @staticmethod
    def 创建启动环境快照(各层:list)->启动环境快照:
        '各层顺序不论。之后按信任顺序查'
        按来源={}
        for 输入层 in 各层:
            变量表={}
            for 名称,变量值 in 输入层['values'].items():
                变量表[启动环境工具.查找键(名称)]=变量值
            路径=输入层['path'] if 'path' in 输入层 else None
            按来源[输入层['source']]=环境层(变量表,路径)
        return 启动环境快照(按来源)

    @staticmethod
    def 取启动环境(上下文:上下文)->启动环境快照:
        '用启动器放进上下文的快照。没有则只用本进程环境'
        既有快照=上下文.get(启动环境键)
        if 既有快照 is not None:
            return 既有快照
        return 启动环境工具.创建启动环境快照([{'source':来源_进程,'values':dict(os.environ)}])

    @staticmethod
    def 经ssh拉起(环境:启动环境快照)->bool:
        '只看进程层非空的 SSH_CONNECTION 或 SSH_TTY'
        for 变量名 in ('SSH_CONNECTION','SSH_TTY'):
            条目=环境.从中取(变量名,(来源_进程,))
            if 条目 is None:
                continue
            if 条目['value']!='':
                return True
        return False

class 环境层:
    '一层已经拷贝好的变量。路径只在文件层上有'
    def __init__(自身,变量表:dict,路径:str|None):
        '变量表按查找键收好。路径没有时为 None'
        自身.变量表=变量表
        自身.路径=路径

class 启动环境快照:
    '一次启动的环境。建好之后不再改'
    def __init__(自身,按来源:dict):
        '按来源收下各层'
        自身._按来源=按来源

    def 从中取(自身,名称:str,来源列表:list|tuple)->dict|None:
        '只在给出的层里按信任顺序找。没有则 None'
        #空值继续往下层找；只有该层写了路径才把 path 放进结果
        表键=启动环境工具.查找键(名称)
        for 来源 in 来源顺序:
            if 来源 not in 来源列表:
                continue
            当前层=自身._按来源[来源] if 来源 in 自身._按来源 else None
            if 当前层 is None or 表键 not in 当前层.变量表:
                continue
            变量值=当前层.变量表[表键]
            if 变量值 is None:
                continue
            条目={'value':变量值,'source':来源}
            if 当前层.路径 is not None:
                条目['path']=当前层.路径
            return 条目
        return None

    @重载运算符('[]')
    def 取(自身,名称:str)->dict|None:
        '按信任顺序找每一层'
        return 自身.从中取(名称,来源顺序)
