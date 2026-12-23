'''开发时把标准输出和标准错误再写一份到调用方指定的文件。本模块只把控制台调成 UTF-8 行缓冲，并复制每段打印。'''
from __future__ import annotations
import os,sys

__all__=['装上','双向输出','归一控制台编码']

文件=None#装上 之后才有


class 双向输出:
    '同一段文本既给控制台也给文件。进程被终止时文件随进程回收'
    def __init__(自身,控制台:object,镜像:object):
        '记下两路目标'
        自身.控制台=控制台
        自身.镜像=镜像

    def write(自身,文本:str)->int:
        '两路都写。带换行就刷，否则控制台被块缓冲时整段日志会迟到'
        自身.控制台.write(文本)
        自身.镜像.write(文本)
        if '\n' in 文本:
            自身.flush()
        return len(文本)

    def flush(自身):
        '两路都刷'
        自身.控制台.flush()
        自身.镜像.flush()

    def isatty(自身)->bool:
        '不是终端，让着色库自己决定不加控制序列'
        return False

    def fileno(自身)->int:
        '转交控制台的描述符，少数库会拿它直接写字节'
        return 自身.控制台.fileno()

    @property
    def buffer(自身)->object:
        '转发底层字节流。werkzeug 之类的库会直接写 buffer'
        return 自身.控制台.buffer

    @property
    def encoding(自身)->str:
        '报控制台的编码，读这一项的人按它决定怎么写'
        return 自身.控制台.encoding

    def reconfigure(自身,**选项:object)->object:
        '转发重配。有人拿 sys.stdout.reconfigure 改编码时落到控制台上'
        return 自身.控制台.reconfigure(**选项)


def 归一控制台编码():
    '把控制台两路都改成 UTF-8 且行缓冲，否则中文乱码、日志成批迟到'
    for 流 in (sys.__stdout__,sys.__stderr__):
        if 流 is None:#重定向过，没有原始流
            continue
        重配=getattr(流,'reconfigure',None)#文本流才有
        if callable(重配):
            重配(encoding='utf-8',errors='backslashreplace',line_buffering=True)


def 装上(路径:str,续写:bool=False):
    '装上镜像。续写为假时清空这一轮的文件，每次新起一次运行就该是一份新文件'
    global 文件
    归一控制台编码()#先让控制台与文件同用 UTF-8
    os.makedirs(os.path.dirname(路径),exist_ok=True)
    文件=open(路径,'a' if 续写 else 'w',encoding='utf-8',buffering=1)
    原文输出=sys.__stdout__ if sys.__stdout__ is not None else sys.stdout#原流可能被外部重定向掉
    原文错误=sys.__stderr__ if sys.__stderr__ is not None else sys.stderr
    sys.stdout=双向输出(原文输出,文件)
    sys.stderr=双向输出(原文错误,文件)
