'解析 git diff-tree --numstat -z 输出'
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from ..异常 import 行数统计错误
__all__=['解析行数统计']

@dataclass(frozen=True)
class 行数条目:
    '一条 numstat。旧路径只在 git 检出重命名时有值'
    路径:str
    增加:int
    删除:int
    二进制:bool
    旧路径:str=None

def 解析行数统计(输出:str)->list:
    """解析 NUL 终止的 numstat 记录；重命名记录空路径后跟旧路径与新路径。
    输出须完整
    """
    队列=deque(输出.split('\0'))
    if len(队列)==0 or 队列[-1]!='':
        raise 行数统计错误('numstat 输出没有以 NUL 结尾')
    队列.pop()
    条目表=[]
    while len(队列)>0:
        记录=队列.popleft()
        第一=记录.find('\t')
        第二=-1 if 第一<0 else 记录.find('\t',第一+1)
        if 第二<0:
            raise 行数统计错误(f'numstat 记录畸形: {记录}')
        新增串=记录[0:第一]
        删除串=记录[第一+1:第二]
        路径=记录[第二+1:]
        目标=路径
        旧路径=None
        if 目标=='':
            旧路径=队列.popleft() if len(队列)>0 else None
            改名后=队列.popleft() if len(队列)>0 else None
            if 旧路径 is None or 改名后 is None:
                raise 行数统计错误('numstat 重命名记录畸形')
            目标=改名后
        二进制=新增串=='-'#git用-标二进制
        增加=0 if 二进制 else int(新增串)
        删除=0 if 二进制 else int(删除串)
        条目表.append(行数条目(目标,增加,删除,二进制,旧路径))
    return 条目表
