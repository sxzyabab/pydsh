'文件工具编辑前后的整文件捕获：首次变更前与轮次结束时各存一份，按字节 SHA-1 内容寻址'
from __future__ import annotations
import os,stat
from dataclasses import dataclass
from ....基础设施.通用工具 import 摘要十六进制
from ..异常 import 捕获错误
__all__=['捕获文件','相同捕获','变更路径']

二进制探测字节=8000#git探测NUL的前缀字节数

@dataclass(frozen=True)
class 捕获记录:
    '一侧捕获。种类为 absent、oversized 或 file；只有 file 才有路径'
    种类:str
    文件:str=None
    二进制:bool=False

def 是否不存在错误(错误:Exception)->bool:
    '文件系统错误是否表示路径不存在'
    if isinstance(错误,FileNotFoundError):
        return True
    return isinstance(错误,OSError) and 错误.errno==2

def 捕获文件(绝对路径:str,目录:str,最大字节:int)->捕获记录|None:
    '把路径当前内容存进内容寻址目录；最多读 maxBytes+1；非缺失且非普通文件返回 None'
    #打不开时，只有路径不存在才记成缺失
    try:
        句柄=open(绝对路径,'rb')
    except OSError as 错误:
        if not 是否不存在错误(错误):
            raise 错误
        return 捕获记录('absent')

    #普通文件最多读到上限加一字节，用来区分超限
    try:
        信息=os.fstat(句柄.fileno())
        if not stat.S_ISREG(信息.st_mode):
            return None
        探针=bytearray(最大字节+1)
        长度=0
        while 长度<len(探针):
            续读块=句柄.read(len(探针)-长度)
            if len(续读块)==0:
                break
            探针[长度:长度+len(续读块)]=续读块
            长度+=len(续读块)
        if 长度>最大字节:
            return 捕获记录('oversized')
        字节=bytes(探针[0:长度])
    finally:
        句柄.close()

    #按 SHA-1 落盘；相同内容已在就共用那一份
    文件=os.path.join(目录,摘要十六进制(字节,'sha1'))
    os.makedirs(目录,exist_ok=True)
    try:
        with open(文件,'xb') as 写出:
            写出.write(字节)
    except FileExistsError:
        pass
    二进制=0 in 字节[0:二进制探测字节]
    return 捕获记录('file',文件,二进制)

def 相同捕获(左侧:捕获记录,右侧:捕获记录)->bool:
    '两侧是否已知内容相同；超限侧永不匹配'
    if 左侧.种类=='absent' or 右侧.种类=='absent':
        return 左侧.种类==右侧.种类
    return 左侧.种类=='file' and 右侧.种类=='file' and 左侧.文件==右侧.文件

def 文本路径(路径值:object)->str|None:
    '非空白字符串，否则 None'
    return 路径值 if isinstance(路径值,str) and 路径值.strip()!='' else None

def 变更路径(名称:str,参数:object)->str|None:
    'write/edit/变更型 str_replace_editor 将改的模型侧路径；其余返回 None'
    if not isinstance(参数,dict):
        return None
    if 名称=='write':
        if 'content' in 参数 and isinstance(参数['content'],str):
            return 文本路径(参数['file_path'] if 'file_path' in 参数 else None)
        return None
    if 名称=='edit':
        if 'old_string' in 参数 and isinstance(参数['old_string'],str) and 'new_string' in 参数 and isinstance(参数['new_string'],str):
            return 文本路径(参数['file_path'] if 'file_path' in 参数 else None)
        return None
    if 名称=='str_replace_editor':
        命令=参数['command'] if 'command' in 参数 else None
        if 命令=='create' or 命令=='str_replace' or 命令=='insert':
            return 文本路径(参数['path'] if 'path' in 参数 else None)
        return None
    return None
