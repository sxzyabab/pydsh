'链接工作树与仓库共享的 Git 目录，经执行世界的文件系统读取。模块不持有状态'
from __future__ import annotations
import os
import re
from dataclasses import dataclass as 数据类
from ...文件系统.文件系统 import 解析选项

__all__=[
    '链接工作树','指针行模式','指针字节上限',
    '是否词法上位于根下','读取指针文件','获取已存在目录',
    '具备仓库条目','查找链接工作树',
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

def 获取已存在目录(文件系统:object,路径:str,当前目录:str)->str|None:
    '把路径解析成它指名的已存在目录。指名的不是目录时为空'
    目标=文件系统.解析(路径,解析选项(当前目录))
    元数据=文件系统.状态(目标)
    if 元数据 is None or 元数据.类型!='directory':
        return None
    return 文件系统.进程路径(目标)

def 具备仓库条目(文件系统:object,共享目录:str)->bool:
    '共享目录是否具备 Git 对 Git 目录要求的 HEAD 文件、objects 与 refs 目录'
    头=文件系统.链接状态('HEAD',解析选项(共享目录))
    对象目录=文件系统.链接状态('objects',解析选项(共享目录))
    引用目录=文件系统.链接状态('refs',解析选项(共享目录))
    if 头 is None or 头.类型!='file':
        return False
    if 对象目录 is None or 对象目录.类型!='directory':
        return False
    if 引用目录 is None or 引用目录.类型!='directory':
        return False
    return True

def 查找链接工作树(文件系统:object,根目录:str)->链接工作树|None:
    '找出与仓库共享的 Git 目录。根下可写的 .git 不能单独作保，对不上 worktree 布局就不给结果'
    #读 .git 指针。管理目录必须已存在，且其父目录名为 worktrees
    检出=获取已存在目录(文件系统,根目录,根目录)
    if 检出 is None:
        return None
    指针文本=读取指针文件(文件系统,'.git',检出)
    if 指针文本 is None:
        return None
    匹配=指针行模式.search(指针文本)
    if 匹配 is None:
        return None
    管理目录=获取已存在目录(文件系统,匹配.group(1),检出)
    if 管理目录 is None:
        return None
    if os.path.basename(os.path.dirname(管理目录))!='worktrees':
        return None
    #commondir 解析回共享目录，gitdir 指回该检出的 .git
    共享目录=os.path.dirname(os.path.dirname(管理目录))
    公共指针=读取指针文件(文件系统,'commondir',管理目录)
    if 公共指针 is None:
        return None
    if 获取已存在目录(文件系统,公共指针,管理目录)!=共享目录:
        return None
    回指文本=读取指针文件(文件系统,'gitdir',管理目录)
    if 回指文本 is None:
        return None
    回指目标=文件系统.解析(回指文本,解析选项(管理目录))
    if 文件系统.进程路径(回指目标)!=os.path.join(检出,'.git'):
        return None
    #两边互不包含，共享目录还得有 HEAD、objects 与 refs
    if 是否词法上位于根下(共享目录,检出):
        return None
    if 是否词法上位于根下(检出,共享目录):
        return None
    if not 具备仓库条目(文件系统,共享目录):
        return None
    return 链接工作树(共享目录,管理目录)
