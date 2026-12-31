'有状态重建历史工具定义，供请求投影使用'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.值 import json值工具
lazy from ..异常 import 会话错误
if 仅类型检查:
    from ..事件.信封 import 会话事件

__all__=['工具历史投影','历史账','历史更新']

@数据类(frozen=True)
class 历史更新:
    '一条开发者消息里已解析的工具追加'
    消息标识:object
    追加:tuple

@数据类(frozen=True)
class 历史账:
    '一条声明序列的基线工具与更新'
    工具:tuple
    更新:tuple

    def 转字典(自身)->dict:
        '交给模型请求前按原键组回'
        return {
            'tools':list(自身.工具),
            'updates':[{'messageId':项.消息标识,'additions':list(项.追加)} for 项 in 自身.更新],
        }

class 工具历史投影:
    '独立于模型能力折叠已提交头与开发者消息'
    def __init__(自身):
        '初始化空投影状态'
        自身._头表={}#按追加所引用的头序号索引的历史声明
        自身._已声明={}#当前声明序列中保留的定义，含已移除工具
        自身._活动=[]
        自身._可用=set()#由基线与已记录更新重建的可用名
        自身._基线序号=None#当前声明序列的起始头；首个头之前缺席
        自身._历史=历史账((),())

    def 应用(自身,事件:会话事件):
        '按日志顺序消费下一则已提交事件。事件含恢复期间的继承事件'
        if 事件.类型=='request/header':
            数据=事件.数据
            if isinstance(数据,dict) and isinstance(数据.get('header'),dict):
                自身._应用头(事件.序号,数据['header'],数据)
            return
        if 事件.类型=='developer/message':
            数据=事件.数据
            if isinstance(数据,dict) and isinstance(数据.get('message'),dict):
                自身._应用开发者消息(数据,数据['message'])

    def _应用头(自身,序号:int,头:dict,数据:dict):
        '吸收一条 request/header；开新序列时重置声明账'
        工具列表=头.get('tools') or []
        自身._头表[序号]=工具列表
        #保留名若换定义会丢掉前缀复用；未改动的恢复名由其记录的追加再次提供
        重声明=any(
            工具['name'] in 自身._已声明 and not json值工具.深相等json(自身._已声明[工具['name']],工具)
            for 工具 in 工具列表
        )
        开新序列=(自身._基线序号 is None
            or 数据.get('reason')=='series'
            or 数据.get('startsSeries') is True
            or 重声明)
        if 开新序列:
            自身._基线序号=序号
            自身._已声明={工具['name']:工具 for 工具 in 工具列表}
            自身._历史=历史账(tuple(工具列表),())
            自身._可用={工具['name'] for 工具 in 工具列表}
        自身._活动=工具列表

    def _应用开发者消息(自身,数据:dict,消息:dict):
        '吸收一条开发者消息里的工具增删'
        头序号=数据.get('headerSeq')
        定义列表=[] if 头序号 is None else 自身._头表.get(头序号)
        追加列表=[]
        for 块 in 消息['content']:
            if not isinstance(块,dict):
                continue
            块类型=块.get('type')
            if 块类型=='tool-removal':
                自身._可用.discard(块.get('toolName'))
                continue
            if 块类型!='tool-addition':
                continue
            工具名=块.get('toolName')
            工具=next((项 for 项 in 定义列表 or [] if 项['name']==工具名),None)
            if 工具 is None:
                raise 会话错误(f'工具历史缺少 {工具名!r} 的定义')
            追加列表.append(工具)
            自身._已声明[工具['name']]=工具
            自身._可用.add(工具名)
        自身._历史=历史账(
            自身._历史.工具,
            自身._历史.更新+(历史更新(消息['id'],tuple(追加列表)),),
        )

    def 快照(自身)->dict:
        '''读取不可变快照；后续事件不会改动它。

        返回当前序列的初始声明与历史上已解析的追加。工具更新发出前写入的会话，
        头与更新可能对不上，那时退回活动头
        '''
        不一致=len(自身._活动)!=len(自身._可用) or any(工具['name'] not in 自身._可用 for 工具 in 自身._活动)
        if 不一致:
            return 历史账(tuple(自身._活动),()).转字典()
        return 自身._历史.转字典()
