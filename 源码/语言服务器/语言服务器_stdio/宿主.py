'通过文件系统缝读取工作区和查询源。工作区是解析后的目录，源是带字节上限的文件文本'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ..语言服务器 import 语言服务器工作区错误,语言服务器源错误
from ...文件系统.文件系统 import 解析选项
if 仅类型检查:
    from ...文件系统.文件系统 import 文件系统

__all__=['宿主工作区','宿主源','规范化工作区','读取宿主源']


@数据类(frozen=True)
class 宿主工作区:
    '规范工作区：池化键、进程路径与文件网址'
    目标:object
    规范路径:str
    文件网址:str


@数据类(frozen=True)
class 宿主源:
    '带上限读出的查询源'
    文件网址:str
    文本:str


def 收成错误消息(错误:object)->str:
    '未知错误收成消息字符串'
    return str(错误)

def 规范化工作区(文件系统:文件系统,工作区根:str)->宿主工作区:
    '通过 ctx.fs 解析并校验一个工作区'
    try:
        目标=文件系统.解析(工作区根,解析选项())
    except Exception as 错误:#对面缝的错误类型不归这里
        raise 语言服务器工作区错误(f'工作区根「{工作区根}」解析不了：{收成错误消息(错误)}',错误)
    try:
        信息=文件系统.状态(目标)
    except Exception as 错误:#stat 失败原样抛，类型仍由对面的缝决定
        raise 错误
    种类=None if 信息 is None else 信息.类型
    if 种类!='directory':
        raise 语言服务器工作区错误(f'工作区根「{工作区根}」不是目录')
    进程路径=文件系统.进程路径(目标)
    文件网址=文件系统.文件网址(目标)
    return 宿主工作区(目标,进程路径,文件网址)

def 读取宿主源(文件系统:文件系统,文件路径:str,工作区:宿主工作区,最大文档字节:int)->宿主源:
    '通过 ctx.fs 解析、约束并读取一份带字节上限的查询源'
    try:
        目标=文件系统.解析(文件路径,解析选项(工作区.规范路径))
    except Exception as 错误:#对面缝的错误类型不归这里
        raise 语言服务器源错误(f'源「{文件路径}」解析不了：{收成错误消息(错误)}',错误)
    if 文件系统.包含(工作区.目标,目标) is False:
        raise 语言服务器源错误(f'源「{文件路径}」解析到了工作区之外')
    块列表=[]
    字节数=0
    #按 UTF-8 字节累计。超限的那一块不收下，读停后再按累计字节报错
    try:
        流=文件系统.流文本(目标)
        for 文本块 in 流:
            if isinstance(文本块,bytes):
                增量=len(文本块)
                文本=文本块.decode('utf-8')
            else:
                文本=文本块
                增量=len(文本.encode('utf-8'))
            字节数+=增量
            if 字节数>最大文档字节:
                break
            块列表.append(文本)
    except Exception as 错误:#流的错误类型由对面的缝决定
        raise 语言服务器源错误(f'无法读取源「{文件路径}」：{收成错误消息(错误)}',错误)
    if 字节数>最大文档字节:
        raise 语言服务器源错误(f'源「{文件路径}」超过 {最大文档字节} 字节上限，读到 {字节数} 字节后停下')
    文件网址=文件系统.文件网址(目标)
    return 宿主源(文件网址,''.join(块列表))
