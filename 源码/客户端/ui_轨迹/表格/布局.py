'账本布局的条目值对象与输入落位规则'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from ..支撑.轨迹记录 import 账本格
lazy from ..支撑.轨迹节点 import 上下文消息,请求记录,助手节点,助手流式

__all__=[
    '系统条目','节点条目','压缩条目','请求条目','已铺格',
    '布局条目工具','输入落位',
]


@dataclass(frozen=True)
class 系统条目:
    '系统提示或工具目录的一次变更。请求与提示文本都可缺'
    序号:object
    变更:dict
    请求:请求记录|None=None
    提示:str|None=None


@dataclass(frozen=True)
class 节点条目:
    '一条事件节点，带它在快照里的下标'
    序号:object
    节点:object
    下标:int=0


@dataclass(frozen=True)
class 压缩条目:
    '一次上下文压缩请求'
    序号:object
    请求:请求记录


@dataclass(frozen=True)
class 请求条目:
    '一次没有可见记录的助手请求'
    序号:object
    请求:请求记录


@dataclass(frozen=True)
class 已铺格:
    '展开阶段的一格：格本身与它挂着的子调用树'
    格:账本格
    子调用:tuple=()


class 布局条目工具:
    '条目排序与条目分类'
    @staticmethod
    def 序号(条目:object)->object:
        '排序键：条目自己的序号，缺席排最前'
        号=条目.序号
        return 0 if 号 is None else 号

    @staticmethod
    def 输入种类(节点:object)->str:
        '上下文节点记成 context，其余记成 user'
        return 'context' if isinstance(节点,上下文消息) else 'user'


class 输入落位:
    '一条输入记录该进哪一轮、哪一步'
    @staticmethod
    def 回合(后续助手:助手节点|None,流式:助手流式|None,最近助手轮:object)->object:
        '下一助手轮，否则流式那一轮，否则最后助手轮加一或 1'
        if 后续助手 is not None:
            return 后续助手.回合
        if 流式 is not None:
            return 流式.回合
        if 最近助手轮 is not None:
            return 最近助手轮+1
        return 1

    @staticmethod
    def 安放(位置:object,后续助手:助手节点|None,流式:助手流式|None,最近助手轮:object)->tuple:
        '插话落在步或轮上。位置认得出就用位置，否则跟着下一助手'
        定位回合=None
        if isinstance(位置,dict):
            if 位置.get('kind')=='step' and isinstance(位置.get('turn'),dict) and isinstance(位置.get('step'),dict):
                return (位置['turn'].get('turn'),位置['step'].get('step'))
            if 位置.get('kind')=='turn' and isinstance(位置.get('turn'),dict):
                定位回合=位置['turn'].get('turn')
        if 后续助手 is not None and (定位回合 is None or 后续助手.回合==定位回合):
            return (后续助手.回合,后续助手.步号 if 后续助手.步号>0 else None)
        if 流式 is not None and (定位回合 is None or 流式.回合==定位回合):
            return (流式.回合,流式.步号 if 流式.步号>0 else None)
        if 定位回合 is not None:
            return (定位回合,None)
        return (1 if 最近助手轮 is None else 最近助手轮,None)
