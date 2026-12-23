from __future__ import annotations
from collections.abc import Callable as 可调用

class 方法空间:
    '已访问方法的缓存表'

    def __init__(自身,命名空间:str,选取:可调用):
        '记下命名空间与按端点选取间谍的函数'
        自身._命名空间=命名空间
        自身._选取=选取
        自身._方法表={}

    def __getattr__(自身,名:str)->object:
        '首次访问时缓存该端点间谍'
        if 名.startswith('_'):#私有名
            raise AttributeError(名)
        if 名 not in 自身._方法表:
            自身._方法表[名]=自身._选取(f'{自身._命名空间}/{名}')
        return 自身._方法表[名]

    def keys(自身)->object:
        '已访问方法名'
        return 自身._方法表.keys()

class 远程代理:
    '已访问命名空间的缓存表'

    def __init__(自身,选取:可调用):
        '记下按端点选取间谍的函数'
        自身._选取=选取
        自身._命名空间表={}

    def __getattr__(自身,名:str)->方法空间:
        '首次访问时缓存命名空间'
        if 名.startswith('_'):#私有名
            raise AttributeError(名)
        if 名 not in 自身._命名空间表:
            自身._命名空间表[名]=方法空间(名,自身._选取)
        return 自身._命名空间表[名]

    def items(自身)->object:
        '已访问命名空间与方法空间'
        return 自身._命名空间表.items()

    def keys(自身)->object:
        '已访问命名空间名'
        return 自身._命名空间表.keys()

def 创建远程代理(选取:可调用)->远程代理:
    '缓存已访问命名空间，并为每个方法暴露当前原生间谍'
    return 远程代理(选取)
