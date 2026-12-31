'校验宿主文档目录。不相对当前工作目录解析'
from __future__ import annotations
lazy import sys
lazy import ntpath as 窗口路径
lazy import posixpath as 正斜杠路径

__all__=['文档目录工具']


class 文档目录工具:
    '校验宿主文档目录。不相对当前工作目录解析'
    @staticmethod
    def 校验文档目录(目录:str,平台:str|None=None)->str:
        '目录必须是完全限定路径。win32 上只有盘符或 UNC 根算数，单斜杠根不算'
        if 平台 is None:
            平台=sys.platform
        路径模块=窗口路径 if 平台=='win32' else 正斜杠路径
        if 平台=='win32':#分开盘符根和单斜杠根
            盘符,其余路径=路径模块.splitdrive(目录)
            if 盘符.startswith('\\\\'):#UNC
                路径根=盘符 if 盘符.endswith('\\') else 盘符+'\\'#服务器共享根
            elif 盘符!='' and len(其余路径)>0 and (其余路径[0]=='\\' or 其余路径[0]=='/'):
                路径根=盘符+其余路径[0]#如 C:\
            elif len(其余路径)>0 and (其余路径[0]=='\\' or 其余路径[0]=='/'):
                路径根=其余路径[0]
            else:
                路径根=''
        else:
            路径根='/' if 目录.startswith('/') else ''
        if (not 路径模块.isabs(目录)) or (平台=='win32' and (路径根=='\\' or 路径根=='/')):
            raise RuntimeError("文档目录必须是完整路径：'"+目录+"'")
        return 路径模块.normpath(目录)
