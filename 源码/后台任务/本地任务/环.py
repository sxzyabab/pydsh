'一份任务背后的有界输出环：绝对字节偏移上的分块、头部淘汰不改已赋值偏移，以及从任意偏移的非消费读取'
from __future__ import annotations
lazy from collections import deque as 双端队列
lazy from dataclasses import dataclass as 数据类,replace as 替换字段
lazy from ...基础设施.通用工具 import utf8字节数,保留utf8尾部字节
lazy from .异常 import 本地任务参数非法

@数据类(frozen=True)
class 追加选项:
    '生产者或泵写一块输出时附带的通道名与缺口标记'
    通道:str|None=None
    缺口在前:bool=False

    @classmethod
    def 从选项(类,选项:dict|None)->追加选项:
        '外部追加调用给的字典；键缺席与显式 None 都表示没有这一项'
        if 选项 is None:
            return 类()
        if type(选项) is not dict:
            raise 本地任务参数非法('追加选项必须是对象')
        通道=选项['channel'] if 'channel' in 选项 else None
        缺口=选项['gapBefore'] if 'gapBefore' in 选项 else None
        return 类(通道,False if 缺口 is None else bool(缺口))

@数据类(frozen=True)
class 输出分块:
    '环里的一块。偏移是绝对字节位置，头部淘汰不改它'
    偏移:int
    文本:str
    通道:str|None=None
    缺口在前:bool=False

    @property
    def 字节数(自身)->int:
        '块文本的 UTF-8 字节数'
        return utf8字节数(自身.文本)

@数据类(frozen=True)
class 偏移读取:
    '从某个偏移读出的保留分块'
    分块:tuple
    下一:int
    有损:bool

class 输出环:
    '偏移在淘汰后仍绝对：最早偏移只前进'
    def __init__(自身):
        '建空环'
        自身.分块=双端队列()
        自身.保留字节=0
        自身.总量=0
        自身.最早=0

    def 追加(自身,文本:str,选项:追加选项,上限:int)->bool:
        '追加一块并按上限修剪头部。空文本不追加'
        if len(文本)==0:
            return False
        字节数=utf8字节数(文本)
        自身.分块.append(输出分块(自身.总量,文本,选项.通道,选项.缺口在前))
        自身.总量+=字节数
        自身.保留字节+=字节数
        自身.修剪(上限)
        return True

    def 修剪(自身,上限:int):
        '丢掉头部直到适合上限。只剩一块还超限时，留 UTF-8 安全尾并标缺口'
        while 自身.保留字节>上限 and len(自身.分块)>1:
            丢掉=自身.分块.popleft()
            自身.保留字节-=丢掉.字节数
        if len(自身.分块)==1 and 自身.分块[0].字节数>上限:
            #分块是冻结值，改写尾段时整块换新，偏移随切掉的字节前移
            单独=自身.分块[0]
            尾文本=保留utf8尾部字节(单独.文本,上限)
            尾字节=utf8字节数(尾文本)
            自身.分块[0]=替换字段(
                单独,
                偏移=单独.偏移+单独.字节数-尾字节,
                文本=尾文本,
                缺口在前=True,
            )
            自身.保留字节=尾字节
        if len(自身.分块)>0:
            自身.最早=自身.分块[0].偏移
        else:
            自身.最早=自身.总量

    def 从偏移读取(自身,起点:int)->偏移读取:
        '与 [起点, 总量) 相交的保留分块。起点早于最早偏移则为有损'
        块列表=[]
        for 分块 in 自身.分块:
            if 分块.偏移+分块.字节数<=起点:
                continue
            块列表.append(分块)
        return 偏移读取(tuple(块列表),自身.总量,起点<自身.最早)

__all__=['追加选项','偏移读取','输出分块','输出环']
