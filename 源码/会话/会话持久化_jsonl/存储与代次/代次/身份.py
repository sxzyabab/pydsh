'代次的物理身份与稳定读取：与代次字节一并捕获的 stat 身份'
import os
import sys
from dataclasses import dataclass as 数据类

__all__=[
    '物理身份','身份串','读取稳定jsonl文件','同步目录','_同步目录',
]

@数据类(frozen=True)
class 代次身份:
    '与代次字节一并捕获的 stat 身份'
    设备:int
    索引节点:int
    大小:int
    修改纳秒:int
    变更纳秒:int

@数据类(frozen=True)
class 稳定读取:
    '一次读完的字节，以及读前或读后的 stat 身份'
    字节:bytes
    身份:代次身份

def 物理身份(状态):
    '与精确代字节一并捕获的 stat 身份'
    return 代次身份(
        状态.st_dev,
        状态.st_ino,
        状态.st_size,
        getattr(状态,'st_mtime_ns',int(状态.st_mtime*1e9)),
        getattr(状态,'st_ctime_ns',int(状态.st_ctime*1e9)),
    )

def 身份串(身份):
    '冒号拼接物理身份字段'
    return ':'.join([
        str(身份.设备),str(身份.索引节点),str(身份.大小),
        str(身份.修改纳秒),str(身份.变更纳秒),
    ])

def 读取稳定jsonl文件(路径,信号=None):
    '以单次重试读取稳定修订；持续写者重叠时返回已提交预读前缀'
    之前=物理身份(os.stat(路径))
    尝试=0
    while True:
        with open(路径,'rb') as 文件:
            字节=文件.read()
        之后=物理身份(os.stat(路径))
        if 身份串(之前)==身份串(之后):
            return 稳定读取(字节,之后)
        if 尝试==1:#第二次仍不稳，交回读前大小以内的前缀
            return 稳定读取(字节[:之前.大小],之前)
        之前=之后
        尝试+=1

def _同步目录(路径):
    'POSIX 下 fsync 父目录；Windows 跳过（写穿命名空间另担）'
    if sys.platform=='win32':
        return#跳过（MoveFileEx WRITE_THROUGH / 注明缺口）
    标志=os.O_RDONLY
    if hasattr(os,'O_DIRECTORY'):
        标志|=os.O_DIRECTORY
    描述符=os.open(路径,标志)
    try:
        os.fsync(描述符)
    finally:
        os.close(描述符)

同步目录=_同步目录#POSIX 目录 fsync
