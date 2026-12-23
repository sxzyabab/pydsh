'分区台账投影成面板标题行，并记住读者拖排的顺序'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from types import SimpleNamespace as 简易命名空间
from typing import TYPE_CHECKING as 仅类型检查
from .槽位 import 槽名分区,环境分区标识
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['分区条目','环境分区标识','投影分区','排序分区','分区源']


@数据类(frozen=True)
class 分区条目:
    '一个分区标题行。标识是登记 id，标题是解析后的字，顺序用来排初次名册'
    标识:str
    标题:str
    顺序:int=0


def 取顺序(项:分区条目)->int:
    '按登记顺序升序'
    return 项.顺序


def 解析标签(标签:object)->object:
    '字符串原样，可调用则取回'
    if 标签 == None:
        return None
    if callable(标签):
        return 标签()
    return 标签


def 投影分区(条目列:list,报告:可调用)->list:
    '''槽位台账收成标题行。
    条目缺 options 时按空表；id 缺省是空串；order 缺省是 0。
    label 缺失、为空或解析为空的行不画，并报告登记方。
    '''
    行=[]
    for 条目 in 条目列:
        选项=条目.get('options',{})
        标识=选项.get('id','')
        标签=解析标签(选项.get('label'))
        if 标签 == None or 标签=='':
            登记方=条目.get('registrant')
            名字='未知登记方' if 登记方 == None else str(登记方)
            报告('ui-session-panel: 分区「'+str(标识)+'」来自 '+名字
                +'，没有标题，已跳过')
            continue
        顺序=0
        if 'order' in 选项 and 选项['order'] != None:
            顺序=选项['order']
        行.append(分区条目(标识=标识,标题=标签,顺序=顺序))
    行.sort(key=取顺序)
    return 行


def 排序分区(分区列:list,偏好:list)->list:
    '''环境永远第一，其余按读者偏好，未点名的插回登记相对位置。
    偏好只认字符串；不认识的标识忽略；一个都不认识时保持登记顺序。
    '''
    #环境不参与偏好，先从其余分区里拆出来
    环境=None
    其余=[]
    for 项 in 分区列:
        if 项.标识==环境分区标识:
            环境=项
        else:
            其余.append(项)

    #认得出的偏好按读者顺序排；一个都不认识就保持登记顺序
    按标识={}
    for 项 in 其余:
        按标识[项.标识]=项
    已见=set()
    有序=[]
    for 标识 in 偏好:
        if type(标识) is not str:
            continue
        if 标识 in 已见:
            continue
        已见.add(标识)
        if 标识 in 按标识:
            有序.append(按标识[标识])
    if len(有序)==0:
        if 环境 == None or (len(分区列)>0 and 分区列[0] is 环境):
            return 分区列
        return [环境]+其余

    #没被点名的插回登记顺序里的相对位置，环境再放回第一
    已名=set()
    for 项 in 有序:
        已名.add(项.标识)
    锚=None
    for 项 in 其余:
        if 项.标识 not in 已名:
            if 锚 == None:
                有序.insert(0,项)
            else:
                有序.insert(有序.index(锚)+1,项)
        锚=项
    if 环境 == None:
        return 有序
    return [环境]+有序


def 分区源(上下文:上下文)->object:
    '''可观察的分区名册，move 把读者顺序写进这一份。
    快照只在槽位版本或顺序值变化时重算，其余时候交回同一份列表。
    槽位台账换代时每个没有标题的登记只记一次警告。
    '''
    顺序={'标识列':[]}

    def 读顺序()->list:
        '当前顺序。两次变化之间是同一个列表'
        return 顺序['标识列']

    def 设顺序(标识列:list):
        '换一份顺序'
        顺序['标识列']=标识列
        上下文.广播('session-panel/order/changed')

    盒={'version':-1,'choice':object(),'sections':[]}

    def 取快照()->list:
        '槽版本或顺序变了才重算'
        下版本=上下文.slots.getVersion(槽名分区)
        下选择=读顺序()
        if 下版本!=盒['version'] or 下选择 is not 盒['choice']:
            报一次=盒['version']!=下版本
            盒['version']=下版本
            盒['choice']=下选择
            偏好=[]
            if type(下选择) is list:
                for 项 in 下选择:
                    if type(项) is str:
                        偏好.append(项)

            def 报告(消息:object):
                '台账换代才记一次'
                if 报一次 is True:
                    上下文.日志.警告(str(消息))

            盒['sections']=排序分区(
                投影分区(上下文.slots.entriesOfSlot(槽名分区),报告),
                偏好,
            )
        return 盒['sections']

    def 移动(标识:str,目标:str,落位:str):
        '环境不能动；目标或自身缺席不动'
        标识列=[]
        for 项 in 取快照():
            标识列.append(项.标识)
        if 标识==目标 or 标识==环境分区标识:
            return None
        if 标识 not in 标识列 or 目标 not in 标识列:
            return None
        其余=[]
        for 项 in 标识列:
            if 项!=标识:
                其余.append(项)
        下标=其余.index(目标)
        if 落位=='after' or 目标==环境分区标识:
            下标=下标+1
        其余.insert(下标,标识)
        设顺序(其余)
        return None

    return 简易命名空间(读快照=取快照,移动=移动)
