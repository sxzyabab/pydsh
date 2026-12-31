'只在已经确认的区间里认出命令，区间外的同样拼写仍是普通文字'
from __future__ import annotations
lazy import re#斜杠与空白
lazy from dataclasses import dataclass as 数据类

__all__=['目标命令引用规则']

斜杠表达式=re.compile(r'(?<!\S)/')#空白边界上的斜杠
空白表达式=re.compile(r'\s')#一个空白


@数据类(frozen=True)
class 命令区间:
    '一条已经确认执行过的命令原文区间。名称不带斜杠'
    起点:int
    终点:int
    名称:str

    def 对上原文(自身,文本:str)->bool:
        '区间里的原文必须正好是斜杠加名称'
        return 文本[自身.起点:自身.终点]=='/'+自身.名称

    def 左边是空白(自身,文本:str)->bool:
        '区间开头要么在文首，要么左边紧邻一个空白'
        if 自身.起点==0:
            return True
        return 空白表达式.search(文本[自身.起点-1:自身.起点]) is not None

    def 右边是空白(自身,文本:str)->bool:
        '区间结尾要么在文末，要么右边紧邻一个空白'
        if 自身.终点==len(文本):
            return True
        return 空白表达式.search(文本[自身.终点:自身.终点+1]) is not None

    def 更近或更长(自身,其他:命令区间)->bool:
        '同起点时取更长的一条，起点更靠前也算更优'
        if 自身.起点!=其他.起点:
            return 自身.起点<其他.起点
        return 自身.终点>其他.终点

    def 转节点(自身)->dict:
        '交回用户文本规则的节点形状'
        return {'id':'command','start':自身.起点,'end':自身.终点,
            'data':{'name':自身.名称}}

    @classmethod
    def 从事实(类,事实值:object)->tuple:
        '把用户文本事实里的区间收成对象。没有事实时一条都不认'
        if 事实值 is None:
            return ()
        return tuple(
            类(起点=项['start'],终点=项['end'],名称=项['name'])
            for 项 in 事实值
        )

    @classmethod
    def 取最佳(类,文本:str,起点:int,上下文:dict)->dict|None:
        '''从起点起取最近、同起点时最长的一条确认命令。

        read 交不出 commands 时按空表：没有事实就一个命令都不认。
        '''
        if 斜杠表达式.search(文本,起点) is None:#后面没有边界斜杠
            return None#不读事实
        区间列=类.从事实(上下文['read']('commands'))#确认过的区间
        最佳=None#还没有命中
        for 区间 in 区间列:#逐段
            if 区间.起点<起点 or 区间.终点>len(文本) or not 区间.对上原文(文本):
                continue#对不上原文
            if not 区间.左边是空白(文本) or not 区间.右边是空白(文本):
                continue#左右不是空白边界
            if 最佳 is None or 区间.更近或更长(最佳):#更近或更长
                最佳=区间#记下
        return None if 最佳 is None else 最佳.转节点()#可能没有


目标命令引用规则={#原文里的命令
    'id':'command',#规则标识
    'order':20,#顺序
    'match':命令区间.取最佳,#匹配
}#规则结束
