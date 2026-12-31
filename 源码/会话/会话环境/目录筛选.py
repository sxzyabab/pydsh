'''会话环境的其余目录里，哪些现在可以授权并列出。

只看执行世界文件系统的观察结果，不持有状态。'''
from __future__ import annotations
lazy import os
lazy from collections.abc import Callable as 可调用

__all__=['目录筛选工具','物理目录','可用目录']


class 目录筛选工具:
    '围绕物理路径是否落在根下的判定'

    @staticmethod
    def 在下面(根:str,路径:str)->bool:
        '物理路径是否就是根或在它下面。判断只看路径拼写'
        剩余=os.path.relpath(路径,根)
        if 剩余=='.':
            return True
        return 剩余!='..' and not 剩余.startswith('..'+os.sep) and not os.path.isabs(剩余)


def 物理目录(路径:str)->str|None:
    '解析成现存目录的物理路径；不是目录就交回 None'
    if not os.path.isdir(路径):
        return None
    return os.path.realpath(路径)


def 可用目录(检查:可调用,主目录:str|None,候选:tuple)->tuple:
    '''按列出顺序挑出这次可以用的目录。

    丢掉：不是自身物理路径下的现存目录（沙箱对可写根的要求）；
    会话主目录本身或在它里面的目录（工作区根已经覆盖）；
    被另一个保留目录包含的目录。'''
    去重=[]
    见过=set()
    for 项 in 候选:
        if 项 in 见过 or not os.path.isabs(项):
            continue
        见过.add(项)
        去重.append(项)
    实际=[检查(项) for 项 in 去重]
    存在=[
        项 for 项,物 in zip(去重,实际)
        if 物==项 and (主目录 is None or not 目录筛选工具.在下面(主目录,项))
    ]
    return tuple(
        项 for 项 in 存在
        if not any(另一个!=项 and 目录筛选工具.在下面(另一个,项) for 另一个 in 存在)
    )
