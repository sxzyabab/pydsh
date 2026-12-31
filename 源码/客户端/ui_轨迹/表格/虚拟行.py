'虚拟化行：把展平后的账本记录编成固定高度的行'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import quote
lazy from ..支撑.轨迹记录 import 账本记录

__all__=['虚拟行','虚拟行编组']

内容行高度=30#普通账本行
折叠摘要高度=20#收起摘要
末端边界高度=9#末尾分隔符的下沿空隙


@数据类(frozen=True)
class 虚拟行:
    '虚拟化器与浏览器滚动共用的一行：条目、高度与行身份'
    条目:tuple
    高度:int
    键:str


class 虚拟行编组:
    '把展平后的记录编成虚拟化器认的行'
    @staticmethod
    def 记录键(记录:账本记录)->str:
        '推导虚拟化器与浏览器滚动共用的行身份'
        身份=quote(记录.格.记录身份(),safe='')#DOM 安全
        if 记录.折叠种类 is None:
            return 身份
        return 身份+'\u0000summary\u0000'+记录.折叠种类#折叠摘要后缀

    @staticmethod
    def 编组(记录列表:tuple|list)->tuple:
        '把仅分隔符记录挂到下一内容行，使虚拟化器永不拥有零高度条目'
        行列表=[]
        待挂=[]#还没遇到内容行的分隔符
        for 逻辑下标,记录 in enumerate(记录列表):
            if 记录.格.只请求:
                待挂.append(记录)#零高度，挂到后面
                continue
            条目组=tuple(待挂)+(记录,)#分隔符跟着这条内容
            待挂=[]
            高度=折叠摘要高度 if 记录.折叠种类 is not None else 内容行高度
            行列表.append(虚拟行(
                条目=条目组,
                高度=高度,
                键=虚拟行编组.记录键(记录),
            ))
        if len(待挂)>0:
            行列表.append(虚拟行(
                条目=tuple(待挂),#末尾分隔符单独成行
                高度=末端边界高度,
                键='|'.join(虚拟行编组.记录键(候选) for 候选 in 待挂),
            ))
        return tuple(行列表)
