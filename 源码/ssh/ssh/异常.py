'''SSH 失败。进程内按类型分辨。

远端可执行文件未找到是「换一条命令」，其余远程失败是协议或远端拒绝。
FS_* 与 SUBPROCESS_EXECUTABLE_NOT_FOUND 只在错误帧进出时出现，由下面两个函数映射'''
from __future__ import annotations
lazy from ...文件系统.文件系统 import 文件系统错误,失败码表

class ssh错误(Exception):
    'SSH 辅助协议失败'

class 远程操作错误(ssh错误):
    '远端操作失败。消息是远端原文'

class 远端可执行文件未找到(远程操作错误,FileNotFoundError):
    '远端没有这个可执行文件。调用方应改命令，不要当成连接断了'

def 从线协议造错误(消息:str,码:object)->ssh错误|文件系统错误:
    '错误帧收成进程内类型。表外的码仍是远程操作错误，不拿没见过的字符串做分支'
    if 码=='SUBPROCESS_EXECUTABLE_NOT_FOUND':
        return 远端可执行文件未找到(消息)
    if isinstance(码,str):
        类型=失败码表.按码取类型(码)
        if 类型 is not None:
            return 类型(消息)
    return 远程操作错误(消息)

def 线协议码(错误:object)->str|None:
    '写出错误帧时从类型取稳定码。没有登记的类型不带码'
    if isinstance(错误,远端可执行文件未找到):
        return 'SUBPROCESS_EXECUTABLE_NOT_FOUND'
    if isinstance(错误,文件系统错误):
        return 失败码表.取失败码(错误)
    return None

def 线协议名(错误:object)->str:
    '错误帧的 name 保持改类型之前的类名，对端若按名字分支仍然对得上'
    if isinstance(错误,文件系统错误):
        return '文件系统错误'
    if isinstance(错误,远程操作错误):
        return '远程操作错误'
    return type(错误).__name__
