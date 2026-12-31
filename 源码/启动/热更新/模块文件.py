'已加载模块文件的磁盘身份，用来找出加载之后变过的模块'
from __future__ import annotations
lazy import os
lazy import shutil
lazy import time
lazy from ...存储.临时目录 import 临时目录工具

时间分辨率毫秒=2000#FAT 修改时间以 2 秒为单位。上次观察前这一窗内改过的未记录文件当作可能变了

class 文件身份工具:
    '已加载模块文件的磁盘身份'
    @staticmethod
    def 读取文件身份(地址:str)->dict|None:
        'inode、大小和修改时间。读不到则空'
        if not 地址.startswith('file:'):
            路径=地址
        else:
            from urllib.parse import urlparse,unquote
            路径=unquote(urlparse(地址).path)
            if len(路径)>2 and 路径[0]=='/' and 路径[2]==':':#Windows 的 /C:
                路径=路径[1:]
        try:
            状态=os.stat(路径)
        except OSError:
            return None
        return {'key':f'{状态.st_ino}:{状态.st_size}:{状态.st_mtime_ns}','modifiedAt':状态.st_mtime*1000}

class 模块文件:
    '记下 inode、大小和修改时间。硬链接改变不记，因为内容没变'
    def __init__(自身):
        '记录表里的空值表示过期，例如上次观察之后才第一次加载的待定模块'
        自身.记录={}
        自身.观察时刻=time.time()*1000

    def 读取文件钟(自身)->float:
        '用新建再删掉的标记文件读文件系统盖章用的钟。建不了就退回系统钟'
        try:
            目录=临时目录工具.开临时目录('hmr-clock')
        except OSError:
            return time.time()*1000
        try:
            标记=os.path.join(目录,'now')
            with open(标记,'w',encoding='utf-8') as 文件:
                文件.write('')
            return os.stat(标记).st_mtime*1000
        finally:
            shutil.rmtree(目录,ignore_errors=True)

    def 比较磁盘身份(自身,地址列表:list)->dict:
        '和磁盘比。返回过期地址，以及每个地址读到的身份'
        过期=set()
        见到={}
        for 地址 in 地址列表:
            身份=文件身份工具.读取文件身份(地址)
            见到[地址]=None if 身份 is None else 身份['key']
            if 身份 is None:
                过期.add(地址)
                continue
            if 地址 in 自身.记录:
                if 自身.记录[地址]!=身份['key']:
                    过期.add(地址)
            elif 身份['modifiedAt']>=自身.观察时刻-时间分辨率毫秒:
                过期.add(地址)
        return {'stale':过期,'seen':见到}

    def 记下观察(自身,地址列表:list,选项:dict|None=None):
        '用给定已加载模块替换全部记录'
        if 选项 is None:
            选项={}
        见到=选项['seen'] if 'seen' in 选项 else {}
        保留=选项['retained'] if 'retained' in 选项 else set()
        时刻=选项['at'] if 'at' in 选项 else 自身.读取文件钟()
        记录={}
        for 地址 in 地址列表:
            if 地址 in 保留:
                记录[地址]=自身.记录.get(地址)
            elif 地址 in 见到:
                记录[地址]=见到[地址]#不重读
            else:
                身份=文件身份工具.读取文件身份(地址)
                if 身份 is None or 身份['modifiedAt']>时刻:
                    记录[地址]=None
                else:
                    记录[地址]=身份['key']
        自身.记录=记录
        自身.观察时刻=时刻

    def 刷新记录(自身,地址列表:list):
        '只更新刚重新求值的模块，其它记录不动'
        for 地址 in 地址列表:
            身份=文件身份工具.读取文件身份(地址)
            自身.记录[地址]=None if 身份 is None else 身份['key']
