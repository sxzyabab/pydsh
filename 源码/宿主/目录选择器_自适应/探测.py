'在 PATH 里探测原生后端能驱动的 Linux 选择器'
from __future__ import annotations
from collections.abc import Callable as 可调用
import os

__all__=['能否执行','有Linux选择器二进制']

Linux选择器二进制=('zenity','kdialog')


def 能否执行(候选:str)->bool:
    '候选路径具有执行权限时为真。不存在或不可执行时为假'
    try:#对应 accessSync(候选, X_OK)
        可执行=os.access(候选,os.X_OK)
    except OSError as 权限错误:
        return False
    return 可执行


def 有Linux选择器二进制(路径值:str|None,可执行谓词:可调用)->bool:
    '扫描一段 PATH，空段跳过。缺席或空串扫不到任何目录'
    if 路径值 is None:#对应 ?? ''
        路径文本=''
    else:
        路径文本=路径值
    for 目录 in 路径文本.split(os.pathsep):
        if 目录=='':
            continue
        #每个目录先试 zenity，再试 kdialog
        for 二进制名 in Linux选择器二进制:
            if 可执行谓词(os.path.join(目录,二进制名)):
                return True
    return False
