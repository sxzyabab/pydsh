'''高度表。按宽度与密度缓存每块行数，供视口按行定位'''
from __future__ import annotations
from dataclasses import dataclass as 数据类

__all__=['高度表']

@数据类(frozen=True)
class _高记录:
    '一条缓存：块修订对应的行数'
    修订:int
    高:int

class 高度表:
    '一份块列表的行高缓存。块自己的渲染缓存负责内容，这里只管行数'
    def __init__(自身,宽:int,密度:object):
        '记下尺寸与密度'
        自身.宽=宽
        自身.密度=密度
        自身._表={}

    def 设宽(自身,宽:int):
        '宽度变了整表作废'
        if 宽==自身.宽:
            return
        自身.宽=宽
        自身._表={}

    def 设密度(自身,密度:object):
        '密度变了整表作废'
        if 密度==自身.密度:
            return
        自身.密度=密度
        自身._表={}

    def 高(自身,块:object)->int:
        '单块行数，按修订缓存'
        记录=自身._表.get(块.键)
        if 记录 is not None and 记录.修订==块.修订:
            return 记录.高
        高=len(块.渲染(自身.宽,自身.密度))
        自身._表[块.键]=_高记录(块.修订,高)
        return 高

    def 总高(自身,块列表:list)->int:
        '全部块的可见行数合计'
        总=0
        for 块 in 块列表:
            总+=自身.高(块)
        return 总

    def 定位(自身,块列表:list,偏移:int)->tuple:
        '把全局行偏移换算成 (块序号,块内行)。越界夹到两端'
        剩余=max(0,偏移)
        for 序号,块 in enumerate(块列表):
            高=自身.高(块)
            if 剩余<高:
                return 序号,剩余
            剩余-=高
        if len(块列表)==0:
            return 0,0
        return len(块列表)-1,max(0,自身.高(块列表[-1])-1)

    def 清理(自身,块列表:list):
        '丢掉已经不在列表里的块，避免长会话里表只增不减'
        存活=set(块.键 for 块 in 块列表)
        for 键 in list(自身._表.keys()):
            if 键 not in 存活:
                del 自身._表[键]
