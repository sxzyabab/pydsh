'把份额与三份存储快照读成一轮浏览要用的字段。这里只有纯函数与一份只读数据类'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '默认工作区名','快捷状态规格','浏览快照','快捷目录工具',
]


默认工作区名='默认工作区'#自动目录建出来的工作区在界面上叫这个


@数据类(frozen=True)
class 快捷状态规格:
    '工作区快捷命令提出的请求。搜索只增，添加在目录忙时不响'
    搜索请求:int=0
    添加请求:bool=False
    目录忙:bool=False
    改名目标:object=None


@数据类(frozen=True)
class 浏览快照:
    '一轮浏览区的全部只读字段'
    是否宽栏:bool
    分组:str
    排序:str
    归档筛选:str
    展开表:dict
    列表:dict
    状态表:dict
    工作区列:list
    归档号:list
    置顶号:list
    有序工作区:list
    有序未分组:list
    有序扁平:list
    活动顺序:dict
    主号:object
    面板开:bool
    可添加:bool
    现在:int
    快捷:快捷状态规格
    搜索快捷:object
    新建快捷:object
    添加快捷:object
    行态:dict


class 快捷目录工具:
    '快捷键目录里按命令标识取行'

    @staticmethod
    def 找快捷(行列:list|None,标识:str)->dict|None:
        '快捷键目录里按命令标识取一行'
        for 行 in 行列 or []:
            if 行['id']==标识:
                return 行
        return None
