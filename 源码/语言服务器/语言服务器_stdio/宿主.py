'通过文件系统缝读取工作区和查询源。工作区是解析后的目录，源是带字节上限的文件文本'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...文件系统.文件系统 import 文件系统

__all__=['宿主工作区','宿主源','宿主错误工具']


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


class 宿主错误工具:
    '把未知错误收成消息字符串'

    @staticmethod
    def 收成错误消息(错误:object)->str:
        '未知错误收成消息字符串'
        return str(错误)
