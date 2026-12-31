'纯文本渲染和文档滚动共用的源行'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['行们','已载页','最后一行']

@数据类(frozen=True)
class 源页:
    '按源偏移排好的一页已加载文本'
    偏移:int
    文本:str
    行数:int


def 行们(页:源页)->list:
    '拆开一页源行。零行页是空列表，空文本但行数为 1 时仍保留一行'
    if 页.行数==0:
        return []
    return 页.文本.split('\n')

def 已载页(页表:dict)->list:
    '按源位置排好已加载的页'
    列=[]
    for 偏移,页 in 页表.items():
        列.append(源页(偏移=int(偏移),文本=页['text'],行数=页['lines']))
    列.sort(key=按偏移)
    return 列

def 按偏移(页:源页)->int:
    '源位置'
    return 页.偏移

def 最后一行(页列:list)->int:
    '已加载前缀的最后一行。没有则 0'
    if len(页列)==0:
        return 0
    末=页列[-1]
    return 末.偏移+末.行数-1
