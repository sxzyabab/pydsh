'本地 bash：只负责 bash -c 和这份配置。规格沿用命令包：补全工作目录和超时后的执行请求'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字符串字段,数字字段
from ...工具.超时 import 定时器延迟上限毫秒
from ..命令 import 断言正有限数,本地执行器
from .异常 import 本地执行错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..命令 import 后台进程句柄

__all__=['环境覆盖','断言可用配置','本地Bash执行器','配置模式']

环境覆盖={'NO_COLOR':'1','TERM':'dumb','PAGER':'cat','GIT_PAGER':'cat'}
默认宽限毫秒=3000
默认溢出字节=64*1024*1024
配置模式={
    'cwd':字符串字段(),
    'timeoutMs':数字字段(默认值=120000),
    'maxTimeoutMs':数字字段(默认值=600000),
    'maxOutputBytes':数字字段(默认值=64000),
    'maxSpillBytes':数字字段(默认值=默认溢出字节),
    'graceMs':数字字段(默认值=默认宽限毫秒),
}
配置前缀='本地 bash'

def 断言可用配置(配置:dict):
    '拒绝跑不起来的设置。宽限还得装得进定时器'
    for 名称 in ('timeoutMs','maxTimeoutMs','maxOutputBytes','maxSpillBytes','graceMs'):
        断言正有限数(本地执行错误,配置前缀,名称,配置[名称])
    if 配置['graceMs']>定时器延迟上限毫秒:
        raise 本地执行错误(f'{配置前缀}：graceMs 不能大于 {定时器延迟上限毫秒}')

class 本地Bash执行器(本地执行器):
    '每次调用一条新的 bash -c'
    错误类型=本地执行错误
    环境覆盖=环境覆盖
    超时标签='bash-local: request.timeoutMs'
    配置前缀=配置前缀
    启动失败前缀='子进程在报告结局之前失败：'
    Config=配置模式
    认到期政策=True

    def __init__(自身,上下文:上下文,配置:dict):
        '空的变更钩子：字段每次命令直接读配置'
        def 变更时():
            return
        super().__init__(上下文,配置,断言可用配置,变更时)

    def 执行(自身,规格:object)->后台进程句柄:
        'bash -c 跑规格里的命令'
        return 自身.按参数表执行(规格,['bash','-c',规格.命令])

default=本地Bash执行器
