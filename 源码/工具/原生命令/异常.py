'''宿主原生命令失败。

`命令未找到` 是可执行文件不在，调用方可以换一条命令。
`原生命令结果非法` 是命令跑了，但结果不能用，改命令也补不出来。
`原生命令不支持` 是这个系统没有这条能力。
`原生命令错误` 是命令跑完非零退出。退出码是进程退出码或 errno，不是错误种类。'''
from __future__ import annotations
__all__=['原生命令错误','命令未找到','原生命令结果非法','原生命令不支持']

class 原生命令错误(Exception):
    '宿主原生命令失败，带退出码和两路捕获输出'
    def __init__(自身,消息:object,退出码:object,标准输出:object,标准错误:object,原因:object):
        super().__init__(消息)
        自身.退出码=退出码
        自身.stdout=标准输出
        自身.stderr=标准错误
        自身.cause=原因

class 命令未找到(原生命令错误,FileNotFoundError):
    '可执行文件不在 PATH'
    def __init__(自身,消息:object,原因:object):
        原生命令错误.__init__(自身,消息,None,'','',原因)

class 原生命令结果非法(原生命令错误,ValueError):
    '命令有输出，但这份输出不能用'
    def __init__(自身,消息:object):
        原生命令错误.__init__(自身,消息,None,'','',None)

class 原生命令不支持(原生命令错误,NotImplementedError):
    '这个系统没有这条原生能力'
    def __init__(自身,消息:object):
        原生命令错误.__init__(自身,消息,None,'','',None)
