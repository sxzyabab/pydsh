'本地 PowerShell：只负责 pwsh argv 和可执行文件解析'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from pydantic import ConfigDict,Field
lazy from ..命令 import 执行器工具,后台进程句柄,本地执行器,外壳配置,到期分类
lazy from .解析 import 可执行路径工具,列出候选可执行文件
lazy from .异常 import 本地执行错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..命令 import 后台进程句柄

__all__=[
    '环境覆盖','编码前导',
    '本地PowerShell执行器','powershell配置',
    '可执行路径工具','列出候选可执行文件',
]

环境覆盖={'NO_COLOR':'1','PAGER':'cat','GIT_PAGER':'cat'}
编码前导='try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); $OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch { $null = $_ }; '
配置前缀='本地 PowerShell'


class powershell配置(外壳配置):
    '本地 PowerShell 的时限与可执行文件。与共用外壳配置同一套字段，多一个 pwsh 路径'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    pwsh路径:str|None=Field(None,alias='pwshPath',description='pwsh 可执行名或路径，省略按包内路径解析')


class 本地PowerShell执行器(本地执行器):
    '每条命令经同一个已解析的 pwsh 可执行文件运行。不认到期政策，总是设截止'
    错误类型=本地执行错误
    环境覆盖=环境覆盖
    超时标签='pwsh-local: request.timeoutMs'
    配置前缀=配置前缀
    启动失败前缀='spawn failed: '
    Config=powershell配置
    认到期政策=False

    def __init__(自身,上下文:上下文,配置:powershell配置):
        '声明的 pwsh 路径变了才重新探测'
        自身.声明路径=配置.pwsh路径
        自身.解析路径=可执行路径工具.解析可执行路径(自身.声明路径)

        def 变更时():
            当前=自身.配置源()
            声明=当前.pwsh路径
            if 声明==自身.声明路径:
                return
            自身.声明路径=声明
            自身.解析路径=可执行路径工具.解析可执行路径(声明)

        super().__init__(上下文,配置,变更时)

    @property
    def 可执行路径(自身)->str:
        '每条命令都经这个可执行文件'
        return 自身.解析路径

    def 参数表(自身,规格:object)->list:
        'pwsh 的 argv。隔离子类包装的就是这一串'
        return [自身.可执行路径,'-NoLogo','-NoProfile','-NonInteractive','-Command',编码前导+规格.命令]

    def 执行(自身,规格:object)->后台进程句柄:
        '按参数表派生'
        return 自身.按参数表执行(规格,自身.参数表(规格))

    def 运行(自身,规格:object)->object:
        '前台跑完并取结果'
        return 自身.执行(规格).结果()

    def 按参数表运行(自身,规格:object,参数表:list)->object:
        '用给定 argv 做前台运行'
        return 自身.按参数表执行(规格,参数表).结果()

    def 启动(自身,规格:object)->后台进程句柄:
        '后台拉起，不套用 timeoutMs'
        return 自身.按参数表启动(规格,自身.参数表(规格))

    def 按参数表启动(自身,规格:object,参数表:list,拉起后通知:可调用|None=None)->后台进程句柄:
        '后台运行忽略超时'
        当前=自身.配置
        try:
            运行中=自身.ctx.subprocess.启动(自身.拉起规格(规格,当前.最大输出字节,参数表))
        except BaseException as 错误:
            执行器工具.标记失败阶段(错误,'拉起后台子进程')
            自身.ctx.日志.警告('命令执行器：拉起后台子进程失败',错误)
            raise
        收集=执行器工具.获取收集流(运行中,自身.错误类型)

        def 分类()->到期分类:
            return 到期分类(False,False)

        进程=后台进程句柄(运行中,收集,规格,自身,分类)
        if 拉起后通知 is not None:
            拉起后通知(进程)
        进程.盯退出()
        return 进程

default=本地PowerShell执行器
