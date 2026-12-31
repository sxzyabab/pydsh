'把保留的应用程序对象接到调用程序当前记了日志的工具绑定上'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .类型 import 观察汇聚端
lazy from .接口 import 创建计算机操作接口,计算机操作接口

__all__=['连接计算机操作']

def 连接计算机操作(获取工具:可调用,收到文本:可调用|None=None)->计算机操作接口:
    '外部程序每次操作都重新取当前的 tools.cua 绑定。拒绝原样传出，不重试'
    def 派发(操作:dict)->object:
        '取当前绑定并调用一次'
        return 获取工具()(操作)
    def 文本(文本值:str)->object:
        '可选文本交给调用方的执行环境'
        if 收到文本 is not None:
            return 收到文本(文本值)
        return None
    def 图像(_截图:dict):
        '标准 tools.cua 结果已经带上截图附件'
        return None
    return 创建计算机操作接口(派发,观察汇聚端(文本,图像))#对象接口