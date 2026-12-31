'分块列表是定容块的单向链。头 dict 用 values 放本块的值，用 previous 指向较旧块。空列表用 None。追加至多复制一块，较旧块共享'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .异常 import 分块列表错误
__all__=['块容量','追加分块列表','迭代分块列表','分块列表模式','分块列表错误']

块容量=64

def 追加分块列表(列表头:dict|None,追加值:object)->dict:
    """追加而不修改输入，最多复制一个 64 值块。
    空列表传 None。
    返回共享未改较旧块的新头 dict"""
    if 列表头 is None or len(列表头['values'])==块容量:
        下一={'values':[追加值]}
        if 列表头 is not None:
            下一['previous']=列表头
        return 下一
    下一={'values':list(列表头['values'])+[追加值]}
    if 'previous' in 列表头:
        下一['previous']=列表头['previous']
    return 下一

def 迭代分块列表(列表头:dict|None):
    """按插入顺序访问全部值。
    空列表传 None。
    按引用产出所存值，不截断"""
    分块节点列表=[]
    while 列表头 is not None:
        分块节点列表.append(列表头)
        列表头=列表头['previous'] if 'previous' in 列表头 else None
    分块节点列表.reverse()
    for 当前块 in 分块节点列表:
        for 存储值 in 当前块['values']:
            yield 存储值

def 分块列表模式(值校验:可调用)->可调用:
    """返回递归校验可调用对象，拒绝空块、超大块与未知字段。
    值校验接收单项并返回规范值或抛错"""
    def 校验(检查点节点:object)->dict:
        '校验非空列表检查点节点'
        #检查点的英文原因串按规则原文保留，空块和超容量在递归 previous 之前拒绝
        if not isinstance(检查点节点,dict):
            raise 分块列表错误('chunked list checkpoint must be an object')
        检查点字段名集=set(检查点节点.keys())
        if not 检查点字段名集.issubset({'values','previous'}):
            raise 分块列表错误('chunked list checkpoint has unknown fields')
        if 'values' not in 检查点节点:
            raise 分块列表错误('chunked list checkpoint requires values')
        原值=检查点节点['values']
        if not isinstance(原值,list):
            raise 分块列表错误('chunked list values must be an array')
        if len(原值)<1 or len(原值)>块容量:
            raise 分块列表错误('chunked list chunk size out of range')
        规范值=[]
        for 存储值 in 原值:
            规范值.append(值校验(存储值))
        规范={'values':规范值}
        if 'previous' in 检查点节点:
            规范['previous']=校验(检查点节点['previous'])
        return 规范
    return 校验
