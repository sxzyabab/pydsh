'本地 PowerShell：只负责 pwsh argv 和可执行文件解析'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
from ...依赖.schemastery import 字符串字段,数字字段
from ...工具.超时 import 定时器延迟上限毫秒
from ..命令 import 断言正有限数,获取收集流,后台进程句柄,本地执行器,到期分类,标记失败阶段
from .解析 import 解析可执行路径,列出候选可执行文件
from .异常 import 本地执行错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..命令 import 后台进程句柄

__all__=[
    '环境覆盖','编码前导','断言可用配置',
    '本地PowerShell执行器','配置模式',
    '解析可执行路径','列出候选可执行文件',
]

环境覆盖={'NO_COLOR':'1','PAGER':'cat','GIT_PAGER':'cat'}
编码前导='try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); $OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch { $null = $_ }; '
默认宽限毫秒=3000
默认溢出字节=64*1024*1024
配置模式={
    'cwd':字符串字段(),
    'timeoutMs':数字字段(默认值=120000),
    'maxTimeoutMs':数字字段(默认值=600000),
    'maxOutputBytes':数字字段(默认值=64000),
    'maxSpillBytes':数字字段(默认值=默认溢出字节),
    'graceMs':数字字段(默认值=默认宽限毫秒),
    'pwshPath':字符串字段(),
}
配置前缀='本地 PowerShell'

def 断言可用配置(配置:dict):
    '拒绝跑不起来的设置。宽限还得装得进定时器'
    for 名称 in ('timeoutMs','maxTimeoutMs','maxOutputBytes','maxSpillBytes','graceMs'):
        断言正有限数(本地执行错误,配置前缀,名称,配置[名称])
    if 配置['graceMs']>定时器延迟上限毫秒:
        raise 本地执行错误(f'{配置前缀}：graceMs 不能大于 {定时器延迟上限毫秒}')

class 本地PowerShell执行器(本地执行器):
    '每条命令经同一个已解析的 pwsh 可执行文件运行。不认到期政策，总是设截止'
    错误类型=本地执行错误
    环境覆盖=环境覆盖
    超时标签='pwsh-local: request.timeoutMs'
    配置前缀=配置前缀
    启动失败前缀='spawn failed: '
    Config=配置模式
    认到期政策=False

    def __init__(自身,上下文:上下文,配置:dict):
        '声明的 pwsh 路径变了才重新探测'
        自身.声明路径=配置['pwshPath'] if 'pwshPath' in 配置 else None
        自身.解析路径=解析可执行路径(自身.声明路径)

        def 变更时():
            当前=自身.配置源()
            声明=当前['pwshPath'] if 'pwshPath' in 当前 else None
            if 声明==自身.声明路径:
                return
            自身.声明路径=声明
            自身.解析路径=解析可执行路径(声明)

        super().__init__(上下文,配置,断言可用配置,变更时)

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
            运行中=自身.ctx.subprocess.启动(自身.拉起规格(规格,当前['maxOutputBytes'],参数表))
        except BaseException as 错误:
            标记失败阶段(错误,'拉起后台子进程')
            自身.ctx.日志.警告('命令执行器：拉起后台子进程失败',错误)
            raise
        收集=获取收集流(运行中,自身.错误类型)

        def 分类()->到期分类:
            return 到期分类(False,False)

        进程=后台进程句柄(运行中,收集,规格,自身,分类)
        if 拉起后通知 is not None:
            拉起后通知(进程)
        进程.盯退出()
        return 进程

default=本地PowerShell执行器
