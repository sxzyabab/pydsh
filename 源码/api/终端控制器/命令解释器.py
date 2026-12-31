'壳选择与可执行文件核验走目标执行提供方。壳剖面是路径、显示名和启动参数'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...子进程.子进程 import 子进程运行时

__all__=['命令解释器工具','发现命令解释器']


class 命令解释器工具:
    '可执行名、壳归类、壳剖面与已配置壳解析'
    @staticmethod
    def 获取可执行名(路径:str)->str:
        '获取路径最后一段，斜杠与反斜杠都算分隔'
        斜杠=路径.rfind('/')
        反斜杠=路径.rfind('\\')
        return 路径[max(斜杠,反斜杠)+1:]

    @staticmethod
    def 归类壳(路径:str)->str:
        '按可执行名归类，忽略大小写和 .exe'
        名称=命令解释器工具.获取可执行名(路径).lower()
        if 名称.endswith('.exe'):
            return 名称[:-4]
        return 名称

    @staticmethod
    def 生成壳剖面(路径:str)->dict:
        'cmd 无参数，PowerShell 用 -NoLogo，其余用 -i'
        种类=命令解释器工具.归类壳(路径)
        if 种类=='cmd':
            参数=[]
        elif 种类=='pwsh' or 种类=='powershell':
            参数=['-NoLogo']
        else:
            参数=['-i']
        return {'path':路径,'name':命令解释器工具.获取可执行名(路径),'args':参数}

    @staticmethod
    def 解析命令解释器(子进程:子进程运行时,已配置:dict|None,信号:object)->dict:
        '解析已配置的壳，或执行环境的默认壳。声明了却解析不了则拒绝'
        剖面=已配置
        if 剖面 is None:
            环境=子进程.终端环境(None)
            默认壳=环境.默认解释器
            if 默认壳 is None:#提供方没声明时，Windows 用 cmd.exe，其它用 /bin/sh
                if 环境.平台=='windows':
                    默认壳='cmd.exe'
                else:
                    默认壳='/bin/sh'
            剖面=命令解释器工具.生成壳剖面(默认壳)
        路径=子进程.解析可执行文件(剖面['path'],None,None)
        结果=dict(剖面)
        结果['path']=路径
        return 结果


def 发现命令解释器(子进程:子进程运行时,已配置:dict|None,候选:list,信号:object)->list:
    '默认壳在前。同名只留最早一条，忽略大小写和 .exe。传输失败则拒绝'
    首选=命令解释器工具.解析命令解释器(子进程,已配置,None)
    找到=[]
    for 一项 in 候选:
        try:
            找到.append(命令解释器工具.解析命令解释器(子进程,命令解释器工具.生成壳剖面(一项),None))
        except Exception as 错误:#没找到就跳过，其余照抛
            if getattr(错误,'name',None)=='SubprocessExecutableNotFoundError':
                找到.append(None)
            else:
                raise
    按种类={}
    for 候选壳 in [首选,*找到]:
        if 候选壳 is None:
            continue
        种类=命令解释器工具.归类壳(候选壳['path'])
        if 种类 not in 按种类:
            按种类[种类]=候选壳
    return list(按种类.values())
