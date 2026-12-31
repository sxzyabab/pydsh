'报告周期、活动区间和给人看的时长。旧报告上读不出的策略按未知处理'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from json import dumps as 编码,loads as 解码
lazy from dataclasses import dataclass as 数据类
lazy from .策略 import 历史毫秒,分钟毫秒
if 仅类型检查:
    from ..记录.校验报告 import 时间线报告

__all__=[
    '报告节奏','周期工具','一天毫秒',
]


@数据类(frozen=True)
class 报告节奏:
    '一份报告节奏的不可变值。策略文本用于会话记录里的旧报告'
    间隔毫秒: object
    汇总因子: tuple

    @staticmethod
    def 从策略文本(文本:object)->报告节奏|None:
        '旧报告的策略文本含间隔和逐层因子。读不出就返回空'
        try:
            值表=解码(文本)
        except (TypeError,ValueError):
            return None
        if not isinstance(值表,list) or len(值表)<1 or len(值表)>5:
            return None
        return 报告节奏(值表[0],tuple(值表[1:]))

    def 策略文本(自身)->str:
        '写回会话记录里的策略文本，键序固定为间隔在后接因子'
        return 编码([自身.间隔毫秒,*自身.汇总因子])

    def 周期表(自身)->tuple:
        '每一层的最短经过时间。真正的工作时长另外算'
        周期表=[自身.间隔毫秒]
        周期=自身.间隔毫秒
        for 因子 in 自身.汇总因子:
            周期=round(周期*因子)
            周期表.append(周期)
        return tuple(周期表)

    def 合法(自身)->bool:
        '每一层都得在子报告过期之前还能排到'
        周期表=自身.周期表()
        if len(周期表)<1 or len(周期表)>5:
            return False
        基底=周期表[0]
        if isinstance(基底,bool) or not isinstance(基底,(int,float)):
            return False
        if 基底>一天毫秒:
            return False
        上一=0
        for 周期 in 周期表:
            if isinstance(周期,bool) or not isinstance(周期,int):
                return False
            if 周期<分钟毫秒 or 周期>历史毫秒 or 周期<=上一:
                return False
            上一=周期
        return True

    def 按层周期(自身,层级:int)->int|None:
        '旧报告按下写时的名义周期。读不出就返回空'
        值表=(自身.间隔毫秒,)+自身.汇总因子
        if 层级>=len(值表):
            return None
        周期=1
        下标=0
        while 下标<=层级:
            因子=值表[下标]
            if isinstance(因子,bool) or not isinstance(因子,(int,float)):
                return None
            if 因子<=0 or 因子>一天毫秒:
                return None
            周期=round(周期*因子)
            下标+=1
        return 周期


秒毫秒=1000
一天毫秒=24*60*分钟毫秒
小时毫秒=60*分钟毫秒


class 周期工具:
    '活动区间合并、报告区间还原与时长格式化'
    @staticmethod
    def 合并区间(区间表:list)->list:
        '把记录到的区间并成有序、互不重叠的一段。空隙里不补活动'
        有序=sorted(区间表,key=周期工具.起点)
        结果=[]
        for 起点,终点 in 有序:
            if 终点<=起点:
                continue
            if len(结果)>0 and 起点<=结果[-1][1]:
                结果[-1][1]=max(结果[-1][1],终点)
            else:
                结果.append([起点,终点])
        return 结果

    @staticmethod
    def 起点(区间:object)->object:
        '排序只看起点'
        return 区间[0]

    @staticmethod
    def 活动区间(活动:dict,起点:int|float,终点:int|float)->list:
        '公开轮次括号是时间依据。还没结束的轮次在请求的上界处截断'
        开放=活动['open']
        来源=list(活动['ranges'])
        if 开放 is not None:
            来源.append([开放,终点])
        裁剪=[]
        for 甲,乙 in 来源:
            左=max(甲,起点)
            右=min(乙,终点)
            if 右>左:
                裁剪.append([左,右])
        return 周期工具.合并区间(裁剪)

    @staticmethod
    def 报告区间(报告:时间线报告,活动:dict|None)->list|None:
        '已保存的区间不再改写。旧报告可以靠还留着的会话活动补出来'
        if 报告.区间 is not None:
            return [[一段[0],一段[1]] for 一段 in 报告.区间]
        if 活动 is None or 报告.起点<活动['start']:
            return None
        return 周期工具.活动区间(活动,报告.起点,报告.终点)

    @staticmethod
    def 已存周期(报告:时间线报告)->int|None:
        '设置变了以后，旧报告仍用它写下时的名义周期'
        节奏=报告节奏.从策略文本(报告.策略)
        if 节奏 is None:
            return None
        return 节奏.按层周期(报告.层级)

    @staticmethod
    def 格式化周期(毫秒:int|float)->str:
        '配置里的周期，给界面看的短标签'
        if 毫秒>=一天毫秒:
            单位='d'
            大小=一天毫秒
        elif 毫秒>=小时毫秒:
            单位='h'
            大小=小时毫秒
        elif 毫秒>=分钟毫秒:
            单位='m'
            大小=分钟毫秒
        else:
            单位='s'
            大小=秒毫秒
        return str(round(毫秒/大小,2))+单位

    @staticmethod
    def 格式化时长(毫秒:int|float)->str:
        '经过时间。不把分钟写成会跳动的小数'
        秒=max(0,毫秒//秒毫秒)
        分钟秒=分钟毫秒//1000
        小时秒=小时毫秒//1000
        if 秒<分钟秒:
            return str(秒)+'s'
        if 秒<小时秒:
            return str(秒//分钟秒)+'m '+str(秒%分钟秒)+'s'
        return str(秒//小时秒)+'h '+str((秒%小时秒)//分钟秒)+'m'
