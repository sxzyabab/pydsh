'解析 git diff-tree --numstat -z 输出'
from __future__ import annotations
lazy from dataclasses import dataclass
__all__=['行数条目']

@dataclass(frozen=True)
class 行数条目:
    '一条 numstat。旧路径只在 git 检出重命名时有值'
    路径:str
    增加:int
    删除:int
    二进制:bool
    旧路径:str=None
