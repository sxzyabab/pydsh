'一份任务背后的有界输出环：绝对字节偏移上的分块、头部淘汰不改已赋值偏移，以及从任意偏移的非消费读取'
from collections import deque
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import utf8字节数,保留utf8尾部字节

@数据类
class 偏移读取:
    '从某个偏移读出的保留分块。出包时才收成 chunks、next、lossy'
    分块:list
    下一:int
    有损:bool

    def 组字典(自身):
        '按偏移读取接口上的字典'
        return {'chunks':自身.分块,'next':自身.下一,'lossy':自身.有损}

@数据类
class 输出分块:
    '环里的一块。对外读出时才收成 at/text/channel/gapBefore'
    偏移:int
    文本:str
    字节数:int
    通道:str=None
    缺口在前:bool=False

    def 线路(自身):
        '读接口上的分块。没有的通道和缺口不写进字典'
        项={'at':自身.偏移,'text':自身.文本}
        if 自身.通道 is not None:
            项['channel']=自身.通道
        if 自身.缺口在前:
            项['gapBefore']=True
        return 项

class 输出环:
    '偏移在淘汰后仍绝对：最早偏移只前进'
    def __init__(自身):
        自身.分块=deque()
        自身.保留字节=0
        自身.总量=0
        自身.最早=0

    def 追加(自身,文本,选项,上限):
        '追加一块并按上限修剪头部。空文本不追加'
        if len(文本)==0:
            return False
        字节数=utf8字节数(文本)
        通道=None
        缺口在前=False
        if 选项 is not None:
            if 'channel' in 选项 and 选项['channel'] is not None:
                通道=选项['channel']
            if 'gapBefore' in 选项 and 选项['gapBefore'] is not None:
                缺口在前=bool(选项['gapBefore'])
        自身.分块.append(输出分块(自身.总量,文本,字节数,通道,缺口在前))
        自身.总量+=字节数
        自身.保留字节+=字节数
        自身.修剪(上限)
        return True

    def 修剪(自身,上限):
        '丢掉头部直到适合上限。只剩一块还超限时，留 UTF-8 安全尾并标缺口'
        while 自身.保留字节>上限 and len(自身.分块)>1:
            丢掉=自身.分块.popleft()
            自身.保留字节-=丢掉.字节数
        if len(自身.分块)==1 and 自身.分块[0].字节数>上限:
            单独=自身.分块[0]
            尾文本=保留utf8尾部字节(单独.文本,上限)
            尾字节=utf8字节数(尾文本)
            单独.偏移+=单独.字节数-尾字节
            单独.文本=尾文本
            单独.字节数=尾字节
            单独.缺口在前=True
            自身.保留字节=尾字节
        if len(自身.分块)>0:
            自身.最早=自身.分块[0].偏移
        else:
            自身.最早=自身.总量

    def 从偏移读取(自身,起点):
        '与 [起点, 总量) 相交的保留分块。起点早于最早偏移则为有损'
        块列表=[]
        for 分块 in 自身.分块:
            if 分块.偏移+分块.字节数<=起点:
                continue
            块列表.append(分块.线路())
        return 偏移读取(块列表,自身.总量,起点<自身.最早)

__all__=['偏移读取','输出分块','输出环']
