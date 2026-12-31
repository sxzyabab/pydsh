'代次文件、选中、头与产物的只读数据形态'
lazy from dataclasses import dataclass as 数据类

__all__=['代次文件','代次选中','代次头','代次产物']


@数据类(frozen=True)
class 代次文件:
    '目录里的一个规范代文件'
    路径:str
    版本:int


@数据类(frozen=True)
class 代次选中:
    '一个会话目录里选出的代'
    源路径:str
    源版本:int
    当代路径:str


@数据类(frozen=True)
class 代次头:
    '一代头译出的当代头与格式状态'
    会话头:dict#落盘会话头属于线协议值
    格式状态:str


@数据类(frozen=True)
class 代次产物:
    '扫到的一份规范代产物'
    会话头:dict#落盘会话头属于线协议值
    格式状态:str
    路径:str
    源版本:int
