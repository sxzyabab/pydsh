'PowerShell 可执行文件解析，无依赖。候选是按安装位置和 PATH 排好的可执行文件路径'
from __future__ import annotations
lazy import os,stat

__all__=('列出候选可执行文件','可执行路径工具')

class 可执行路径工具:
    'PowerShell 可执行文件解析'

    @staticmethod
    def 获取环境值(环境:dict,环境键:str,缺省:str|None=None)->str|None:
        '环境字典里有该键则取值，否则交缺省'
        if 环境键 not in 环境:
            return 缺省
        return 环境[环境键]

    @staticmethod
    def 解析可执行路径(配置路径:str|None=None,环境:dict|None=None,平台:str|None=None)->str:
        '显式配置原样返回。Windows 取第一个存在的候选，否则交给 PATH 上的 pwsh'
        if 环境 is None:
            环境=os.environ
        #os.name 为 nt 时写成上游的 win32
        if 平台 is None:
            平台='win32' if os.name=='nt' else os.name
        if 配置路径 is not None and len(配置路径)>0:
            return 配置路径
        if 平台=='win32':
            for 候选 in 列出候选可执行文件(环境):
                if 候选存在(候选):
                    return 候选
        return 'pwsh'

def 列出候选可执行文件(环境:dict|None=None)->list:
    '按安装位置与 PATH 列出 pwsh 候选，新版本在前'
    if 环境 is None:
        环境=os.environ
    #Program Files 与 SystemRoot 的缺省值是经典安装路径
    程序目录=可执行路径工具.获取环境值(环境,'ProgramFiles','C:\\Program Files')
    系统根=可执行路径工具.获取环境值(环境,'SystemRoot','C:\\Windows')
    候选列表=[os.path.join(程序目录,'PowerShell','7','pwsh.exe')]
    #Windows 的 PATH 用分号，setx 会加引号，Store 别名也在这里
    路径值=可执行路径工具.获取环境值(环境,'PATH','')
    for 条目 in 路径值.split(';'):
        整理=条目.strip()
        if 整理.startswith('"'):
            整理=整理[1:]
        if 整理.endswith('"'):
            整理=整理[:-1]
        if len(整理)==0:
            continue
        候选列表.append(os.path.join(整理,'pwsh.exe'))
    #5.1 仍在 System32 的 WindowsPowerShell
    候选列表.append(os.path.join(系统根,'System32','WindowsPowerShell','v1.0','powershell.exe'))
    return 候选列表

def 候选存在(候选:str)->bool:
    'lstat 不跟随重解析点，从而看见 Store 执行别名'
    try:
        信息=os.lstat(候选)
    except OSError:
        return False
    模式=信息.st_mode
    return stat.S_ISREG(模式) or stat.S_ISLNK(模式)

