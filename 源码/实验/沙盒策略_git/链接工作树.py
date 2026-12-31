'链接工作树与仓库共享的 Git 目录，经执行世界的文件系统读取。模块不持有状态'
from __future__ import annotations
lazy import os
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ...文件系统.文件系统 import 解析选项

__all__=[
    '链接工作树','指针行模式','指针字节上限',
    '链接工作树工具',
]

#链接工作树 .git 文件里的 gitdir 行。按行首锚定，取到行尾，与上游同一份模式
指针行模式=re.compile(
    r'^gitdir:[ \t]*(.+?)[ \t\r]*$',
    re.ASCII|re.MULTILINE,
)

#一个指针文件只有一行路径。Linux 的 PATH_MAX 是 4096，macOS 是 1024，这里留足余量
指针字节上限=8192

@数据类(frozen=True)
class 链接工作树:
    '一个链接工作树共用的 Git 目录，以及其中指明该工作树的管理目录'
    共享目录:str
    管理目录:str

class 链接工作树工具:
    '经文件系统读取链接工作树布局时共用的路径与指针判定'
    @staticmethod
    def 是否词法上位于根下(根目录:str,路径:str)->bool:
        '根目录是否包含路径。只按拼写判断，不解析符号链接，也不看目标是否存在'
        try:
            剩余=os.path.relpath(路径,根目录)
        except ValueError:
            #不同盘符之间没有相对路径，等价于上游算出绝对路径后判否
            return False
        if len(剩余)==0 or 剩余=='.':
            return True
        if 剩余=='..' or 剩余.startswith('..'+os.sep):
            return False
        return not os.path.isabs(剩余)

    @staticmethod
    def 读取指针文件(文件系统:object,名称:str,目录:str)->str|None:
        '读取目录里作为普通文件的指针文本。不是普通文件或内容为空时为空'
        元数据=文件系统.链接状态(名称,解析选项(目录))
        if 元数据 is None or 元数据.类型!='file':
            return None
        目标=文件系统.解析(名称,解析选项(目录))
        原始=文件系统.读取字节(目标,指针字节上限)
        #坏字节收成替换符，与上游 TextDecoder 的默认行为一致；带替换符的路径随后必然解析不到
        文本=原始.decode('utf-8-sig',errors='replace').strip()
        if len(文本)==0:
            return None
        return 文本

    @staticmethod
    def 获取已存在目录(文件系统:object,路径:str,当前目录:str)->str|None:
        '把路径解析成它指名的已存在目录。指名的不是目录时为空'
        目标=文件系统.解析(路径,解析选项(当前目录))
        元数据=文件系统.状态(目标)
        if 元数据 is None or 元数据.类型!='directory':
            return None
        return 文件系统.进程路径(目标)
