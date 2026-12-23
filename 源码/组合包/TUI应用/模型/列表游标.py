'''列表游标。选中位、过滤串与键盘移动，纯状态'''
from __future__ import annotations
from collections.abc import Callable as 可调用
__all__=['列表游标']

class 列表游标:
    '一份按过滤串筛过的列表，加一个选中位。过滤串只比键函数给出的标题'
    def __init__(自身,键:可调用):
        '键是取标题的函数'
        自身.选中=0
        自身.过滤=''
        自身.过滤中=False
        自身.键=键

    def 可见(自身,项列表:list)->list:
        '按过滤串筛，交回下标表'
        if 自身.过滤=='':
            return list(range(len(项列表)))
        词=自身.过滤.lower()
        return [序 for 序,项 in enumerate(项列表) if 词 in 自身.键(项).lower()]

    def 选中位(自身,项列表:list)->int:
        '夹进可见范围的选中下标；绘制与当前项共用同一份'
        可见=自身.可见(项列表)
        if len(可见)==0:
            return 0
        return max(0,min(自身.选中,len(可见)-1))

    def 当前(自身,项列表:list)->object:
        '选中项；空列表交回 None'
        可见=自身.可见(项列表)
        if len(可见)==0:
            return None
        return 项列表[可见[自身.选中位(项列表)]]

    def 夹住(自身,项列表:list):
        '把选中位夹进可见范围'
        上限=max(0,len(自身.可见(项列表))-1)
        自身.选中=max(0,min(自身.选中,上限))

    def 移动(自身,步:int,项列表:list):
        '按步数移动并夹住'
        上限=max(0,len(自身.可见(项列表))-1)
        自身.选中=max(0,min(自身.选中+步,上限))

    def 开始过滤(自身):
        '进入过滤输入'
        自身.过滤中=True
        自身.过滤=''
        自身.选中=0

    def 过滤退格(自身):
        '删一个过滤字符'
        自身.过滤=自身.过滤[:-1]
        自身.选中=0

    def 过滤加字(自身,字符:str):
        '追加一个过滤字符'
        自身.过滤=自身.过滤+字符
        自身.选中=0

    def 结束过滤(自身):
        '退出过滤输入，保留过滤串'
        自身.过滤中=False
