'把观察到的沙箱运行器失败与文件效果拒绝分类'
from __future__ import annotations
lazy import os,stat
lazy from dataclasses import dataclass as 数据类
lazy from errno import EACCES as 权限拒绝,ENOENT as 不存在

__all__=('运行器失败工具','运行器失败明细','运行器失败规则','隔离结果')

可执行派生码=frozenset(('EACCES','ENOENT',权限拒绝,不存在))

@数据类(frozen=True)
class 运行器失败明细:
    '分类命中的那一行标准错误'
    细节:str

@数据类(frozen=True)
class 运行器失败规则:
    '一条运行器失败证据规则'
    致命签名:tuple
    允许退出码:tuple|None=None
    说明行:tuple|None=None

@数据类(frozen=True)
class 隔离结果:
    '一次隔离包装交出的 argv、强制程度、拒绝签名与运行器失败规则'
    参数表:tuple
    强制:str
    拒绝签名:tuple
    运行器失败规则:tuple

class 运行器失败工具:
    '把观察到的沙箱运行器失败与文件效果拒绝分类'

    @staticmethod
    def 是否运行器派生失败(错误:object,运行器程序:str|None,工作目录:str)->bool:
        '只在工作目录可进入时，把 ENOENT/EACCES 归到 argv[0] 的运行器。证据不足则否'
        if 运行器程序 is None:
            return False
        try:
            信息=os.stat(工作目录)
            if not stat.S_ISDIR(信息.st_mode):
                return False
            if not os.access(工作目录,os.X_OK):
                return False
        except OSError:
            return False
        if not isinstance(错误,OSError):
            return False
        错误码=错误.errno
        if 错误码==权限拒绝:
            码名='EACCES'
        elif 错误码==不存在:
            码名='ENOENT'
        else:
            码名=''
        if 错误码 not in 可执行派生码 and 码名 not in 可执行派生码:
            return False
        系统调用=getattr(错误,'syscall',None)
        if not isinstance(系统调用,str):
            系统调用=None
        错误路径=getattr(错误,'filename',None)
        精确=f'spawn {运行器程序}'
        if 错误路径 is None:
            return 系统调用==精确
        if not isinstance(错误路径,str) or len(错误路径)==0 or 错误路径!=运行器程序:
            return False
        return 系统调用 is None or 系统调用=='spawn' or 系统调用==精确

    @staticmethod
    def 分类运行器失败(退出码:int|None,标准错误:str,规则表:tuple)->运行器失败明细|None:
        '按运行器失败规则分类已结算进程。退出码单独不能证明是运行器失败'
        if 退出码 is None or 退出码==0:
            return None
        规范化=[行[:-1] if 行.endswith('\r') else 行 for 行 in 标准错误.split('\n')]
        for 规则 in 规则表:
            if 规则.允许退出码 is not None and 退出码 not in 规则.允许退出码:
                continue
            信息行=set()
            if 规则.说明行 is not None:
                for 信息项 in 规则.说明行:
                    信息行.add(信息项.lower())
            致命=[签名.lower() for 签名 in 规则.致命签名 if len(签名.strip())>0]
            for 行 in 规范化:
                小写=行.lower()
                if 小写 in 信息行:
                    continue
                for 签名 in 致命:
                    if 签名 in 小写:
                        return 运行器失败明细(行)
        return None

    @staticmethod
    def 匹配签名(退出码:int|None,标准错误:str,签名表:tuple)->bool:
        '非零退出，且 stderr 大小写不敏感地含任一签名'
        if 退出码 is None or 退出码==0:
            return False
        小写=标准错误.lower()
        for 签名 in 签名表:
            if 签名.lower() in 小写:
                return True
        return False
