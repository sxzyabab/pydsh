from __future__ import annotations
lazy from collections.abc import Callable as 可调用

__all__=[
    '空键','空回合','空项','空列表','文档位置在后',
    '快照比较','快照索引',
]

空键=[]
空回合=[]
空项=[]
空列表=[]
文档位置在后=4


class 快照比较:
    '快照增量里按身份比对的几处判断'
    @staticmethod
    def 引用相同(左:list,右:list)->bool:
        '长度和每一项身份都一样'
        if len(左)!=len(右):
            return False
        下标=0
        for 值 in 左:
            if 值 is not 右[下标]:
                return False
            下标+=1
        return True


class 快照索引:
    '快照内部按回合与步骤建索引的几件小工具'
    @staticmethod
    def 缓存源(表:dict,键:object,创建:可调用)->object:
        '同一个键始终是同一份源'
        if 键 not in 表:
            表[键]=创建()
        return 表[键]

    @staticmethod
    def 步骤键(回合:object,步:object)->str:
        '回合和步骤合成索引键'
        return str(回合)+':'+str(步)

    @staticmethod
    def 更新索引(先前:dict,下一可变:dict)->dict:
        '成员列表没变就留着旧引用'
        下一={}
        键集=set(先前.keys())
        键集.update(下一可变.keys())
        for 键 in 键集:
            之前=先前.get(键,空键)
            候选=下一可变.get(键,空键)
            值=之前 if 快照比较.引用相同(之前,候选) else 候选
            if len(候选)>0:
                下一[键]=值
        return 下一
