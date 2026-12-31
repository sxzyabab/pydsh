'定位托管的 lark-cli'
from __future__ import annotations
lazy import os,sys

__all__=['程序名','解析可执行']

程序名='lark-cli'

def 解析可执行(bin目录:str|None=None)->str:
    '绝对路径；未给 binDir 时要求调用方配置'
    文件=程序名+('.exe' if sys.platform=='win32' else '')
    if bin目录 is None or bin目录=='':
        raise RuntimeError('feishu：请把 binDir 设为存放 '+文件+' 的目录')
    路径=os.path.join(bin目录,文件)
    if not os.path.isfile(路径):
        raise RuntimeError('feishu：'+路径+' 不可执行；请批准 @larksuite/cli 的安装脚本，或设置 binDir')
    return 路径
