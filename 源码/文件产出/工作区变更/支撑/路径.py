'变更文件的路径归类与展示形态'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from pathlib import PurePath
if 仅类型检查:
    from .类型 import 工作区变更文件
__all__=[
    '变更路径工具','比较展示',
]

class 变更路径工具:
    '变更文件路径的斜杠化、归属判定与规范拼写'

    @staticmethod
    def 转斜杠路径(路径:str)->str:
        '把原生相对路径改成斜杠分隔'
        return '/'.join(路径.split(os.sep))

    @staticmethod
    def 是否位于内(根路径:str,路径:str)->bool:
        '路径是否为根本身或位于其下'
        try:
            PurePath(路径).relative_to(根路径)
        except ValueError:#不在根下或跨盘，不算位于其下
            return False
        return True

    @staticmethod
    def 规范路径(路径:str)->str:
        '符号链接解析后的路径；尚不存在时经最近已存在祖先解析并拼回缺失后缀'
        缺失=[]
        尝试路径=路径
        while True:
            try:
                return os.path.join(os.path.realpath(尝试路径),*缺失) if len(缺失)>0 else os.path.realpath(尝试路径)
            except OSError:
                父路径=os.path.dirname(尝试路径)
                if 父路径==尝试路径 or os.path.dirname(父路径)==父路径:
                    return 路径
                缺失.insert(0,os.path.basename(尝试路径))
                尝试路径=父路径

def 比较展示(左项:工作区变更文件,右项:工作区变更文件)->int:
    '按展示路径码元序比较两条变更文件'
    左显=左项.展示
    右显=右项.展示
    if 左显<右显:
        return -1
    if 左显>右显:
        return 1
    return 0
