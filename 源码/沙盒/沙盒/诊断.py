'把观察到的沙箱运行器失败与文件效果拒绝分类'
import os,stat
from dataclasses import dataclass as 数据类
from errno import EACCES as 权限拒绝,ENOENT as 不存在

__all__=('是否运行器派生失败','分类运行器失败','匹配签名')

可执行派生码=frozenset(('EACCES','ENOENT',权限拒绝,不存在))

@数据类(frozen=True)
class 运行器失败明细:
    '分类命中的那一行标准错误'
    细节:str

    def 组字典(自身):
        '命令包按 detail 读'
        return {'detail':自身.细节}

def 可进入工作目录(路径):
    '派生出来的工作目录是否是可进入的目录。这次检查不与 spawn 原子'
    try:
        信息=os.stat(路径)
        if not stat.S_ISDIR(信息.st_mode):
            return False
        return os.access(路径,os.X_OK)
    except OSError:
        return False

def 是否运行器派生失败(错误,运行器程序,工作目录):
    '只在工作目录可进入时，把 ENOENT/EACCES 归到 argv[0] 的运行器。证据不足则否'
    if 运行器程序 is None or not 可进入工作目录(工作目录):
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

def 分类运行器失败(退出码,标准错误,规则表):
    '按运行器失败规则分类已结算进程。退出码单独不能证明是运行器失败'
    if 退出码 is None or 退出码==0:
        return None
    规范化=[行[:-1] if 行.endswith('\r') else 行 for 行 in 标准错误.split('\n')]
    for 规则 in 规则表:
        if 'allowedExitCodes' in 规则 and 退出码 not in 规则['allowedExitCodes']:
            continue
        信息行=set()
        if 'informationalLines' in 规则 and 规则['informationalLines'] is not None:
            for 信息项 in 规则['informationalLines']:
                信息行.add(信息项.lower())
        致命=[签名.lower() for 签名 in 规则['fatalSignatures'] if len(签名.strip())>0]
        for 行 in 规范化:
            小写=行.lower()
            if 小写 in 信息行:
                continue
            for 签名 in 致命:
                if 签名 in 小写:
                    return 运行器失败明细(行).组字典()
    return None

def 匹配签名(退出码,标准错误,签名表):
    '非零退出，且 stderr 大小写不敏感地含任一签名'
    if 退出码 is None or 退出码==0:
        return False
    小写=标准错误.lower()
    for 签名 in 签名表:
        if 签名.lower() in 小写:
            return True
    return False
