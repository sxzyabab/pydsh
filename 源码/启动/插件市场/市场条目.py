'市场条目的安装事实标注：版本比较、安装状态与运行时兼容'
from __future__ import annotations
lazy import re

__all__=['版本工具']

版本表达式=re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$')#SemVer

class 版本工具:
    '市场版本的拆分与先行段判断'
    @staticmethod
    def 拆版本(文本:object)->tuple|None:
        '合法 SemVer 拆成主次补丁和先行段。不合法则没有'
        if not isinstance(文本,str):
            return None
        匹配=版本表达式.fullmatch(文本)
        if 匹配 is None:
            return None
        return (int(匹配.group(1)),int(匹配.group(2)),int(匹配.group(3)),匹配.group(4))

    @staticmethod
    def 有先行(文本:object)->bool:
        '版本带先行段。不合法则没有'
        拆开=版本工具.拆版本(文本)
        return 拆开 is not None and 拆开[3] is not None
