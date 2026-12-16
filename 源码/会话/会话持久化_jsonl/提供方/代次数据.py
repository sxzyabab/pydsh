'代次文件、选中与产物的数据形态'
from dataclasses import dataclass as 数据类
from ....会话.会话持久化 import 持久化错误

__all__=['代次文件','代次选中','代次头','代次产物','断言zstd头帧']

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
    会话头:dict
    格式状态:str

@数据类(frozen=True)
class 代次产物:
    '扫到的一份规范代产物'
    会话头:dict
    格式状态:str
    路径:str
    源版本:int

def 断言zstd头帧(明文):
    '断言可独立解码的第一帧只含头记录'
    if len(明文)==0 or 明文.find(b'\n')!=len(明文)-1:
        raise 持久化错误('Zstandard 会话日志损坏：首帧不是恰好一行头')
