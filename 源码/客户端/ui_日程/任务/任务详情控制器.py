'任务详情页的草稿、页签和删除确认状态。列表页和右栏任务页共用'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..日程.日程格式 import 日程记录
lazy from ..选择器.目录源 import 目录快照

__all__=['任务详情控制器','任务详情快照']


@数据类(frozen=True)
class 任务详情快照:
    '这一轮详情页要的那条记录、那一份草稿、元素标识与确认标识'
    记录:日程记录|None
    任务:日程记录|None
    元素标识:str
    确认标识:str|None
    属性:dict


class 任务详情控制器:
    '列表页和任务页共用的草稿、页签和删除确认'

    def __init__(自身):
        '一开始没有选中的任务'
        自身.草稿=None
        自身.页签='rule'
        自身.确认标识=None
        自身.上次=None
        自身.元素标识='dsh-schedule-detail-0'
        自身.序号=0

    def 设确认(自身,标识:str|None):
        '打开或关掉删除确认'
        自身.确认标识=标识

    def 设页(自身,页签:str):
        '规则或运行记录'
        自身.页签=页签

    def 设草稿(自身,任务:日程记录|None):
        '保存进行中时留下这一条，避免目录刷新把它卸掉'
        自身.草稿=任务

    def 快照(自身,注入:dict,目录:目录快照,任务标识:str|None)->任务详情快照:
        '换任务就清草稿。记录没了但草稿还在就继续显示'
        if 任务标识!=自身.上次:
            自身.草稿=None
            自身.页签='rule'
            自身.确认标识=None
            自身.上次=任务标识
            自身.序号=自身.序号+1
            自身.元素标识='dsh-schedule-detail-'+str(自身.序号)
        记录=目录.查记录(任务标识)
        任务=记录
        if 任务 is None and 自身.草稿 is not None and 自身.草稿.标识==任务标识:
            任务=自身.草稿
        属性=dict(注入)
        属性['status']=目录.状态
        属性['deleting']=目录.删除中
        属性['id']=自身.元素标识
        属性['onEditState']=自身.设草稿
        属性['tab']=自身.页签
        属性['onTabChange']=自身.设页
        属性['confirmId']=自身.确认标识
        属性['onConfirm']=自身.设确认
        return 任务详情快照(
            记录=记录,任务=任务,元素标识=自身.元素标识,
            确认标识=自身.确认标识,属性=属性,
        )
