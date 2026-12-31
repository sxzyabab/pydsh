'从配置或环境安装 LLM 回放。会话夹具解析在 会话夹具.py，脚本处理在 回放脚本.py'
from __future__ import annotations
lazy import os
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    异常,
    会话夹具,
    回放脚本,
    回放实现,
)
lazy from .异常 import 回放错误
lazy from .会话夹具 import 会话夹具工具
lazy from .回放脚本 import 回放脚本工具
lazy from .回放实现 import 回放安装器
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    'LLM回放插件','会话夹具工具','回放脚本工具','回放安装器',
]

class LLM回放插件:
    '从配置或环境安装回放'
    依赖=['llm']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '解析夹具路径并安装回放'
        上下文=自身.上下文
        配置=自身.配置值
        if 配置 is None:
            配置={}
        文件=配置.get('file') or os.environ.get('DSH_SNAPSHOT_FILE')
        if 文件 is None or 文件=='':
            raise 回放错误('llm-replay: 需要夹具路径（Config.file 或 $DSH_SNAPSHOT_FILE）')
        回放安装器.校验已配置模型(配置.get('providers'))
        覆盖=配置.get('overrideFile') or os.environ.get('DSH_SNAPSHOT_OVERRIDE')
        子环境=os.environ.get('DSH_SNAPSHOT_CHILD_FILES')
        if 'childFiles' not in 配置:
            子文件=子环境.split(os.pathsep) if 子环境 else []
        else:
            子文件=配置['childFiles']
        回放配置={'file':文件,'childFiles':子文件}
        if 覆盖:
            回放配置['overrideFile']=覆盖
        if 配置.get('providers') is not None:
            回放配置['providers']=配置['providers']
        if 配置.get('paceMs') is not None:
            回放配置['paceMs']=配置['paceMs']
        回放安装器.安装LLM回放(上下文,回放配置)

default=LLM回放插件
