'''命令行失败。

`命令错误` 是帮助、解析拒绝和程序主动退出，调用方拿 exitCode 结束进程。
`启动错误` 是启动器没把命令行服务装上，调用方当配置坏了，不能当成用户打错参数。

commander.* 不再挂在异常上。是否走退出只看是不是命令错误。'''
from __future__ import annotations
__all__=('命令错误','启动错误')

class 命令错误(Exception):
    '帮助、版本、解析错误或程序主动拒绝。exitCode 是进程退出码'
    def __init__(自身,消息:str,退出码:int=1):
        super().__init__(消息)
        自身.exitCode=退出码

class 启动错误(RuntimeError):
    '启动器未提供命令行服务或程序未声明 action'
