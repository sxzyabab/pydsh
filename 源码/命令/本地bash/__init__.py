'本地 bash：只负责 bash -c 和这份配置。规格沿用命令包：补全工作目录和超时后的执行请求'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import ConfigDict
lazy from ..命令 import 本地执行器,外壳配置
lazy from .异常 import 本地执行错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..命令 import 后台进程句柄

__all__=['环境覆盖','本地Bash执行器','bash配置']

环境覆盖={'NO_COLOR':'1','TERM':'dumb','PAGER':'cat','GIT_PAGER':'cat'}
配置前缀='本地 bash'


class bash配置(外壳配置):
    '本地 bash 的时限与输出预算。与共用外壳配置同一套字段'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)


class 本地Bash执行器(本地执行器):
    '每次调用一条新的 bash -c'
    错误类型=本地执行错误
    环境覆盖=环境覆盖
    超时标签='bash-local: request.timeoutMs'
    配置前缀=配置前缀
    启动失败前缀='子进程在报告结局之前失败：'
    Config=bash配置
    认到期政策=True

    def __init__(自身,上下文:上下文,配置:bash配置):
        '空的变更钩子：字段每次命令直接读配置'
        def 变更时():
            return
        super().__init__(上下文,配置,变更时)

    def 执行(自身,规格:object)->后台进程句柄:
        'bash -c 跑规格里的命令'
        return 自身.按参数表执行(规格,['bash','-c',规格.命令])

default=本地Bash执行器
