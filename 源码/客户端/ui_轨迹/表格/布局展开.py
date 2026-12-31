'账本布局的展开：把助手节点、工具结果与子调用摊成格'
from __future__ import annotations
lazy from ..支撑.轨迹记录 import 账本格,轨迹时长工具,助手指标
lazy from ..支撑.轨迹节点 import 助手节点,工具块,轨迹快照
lazy from .布局 import (
    系统条目,节点条目,压缩条目,请求条目,已铺格,布局条目工具,
)

__all__=['工具索引','布局展开','布局条目']


class 工具索引:
    '一次折叠里共用的三张表：工具结果、调用起点与调用树。按调用标识查'
    def __init__(自身,节点列:tuple,运行中:tuple):
        '从事件节点与运行中调用建表'
        自身.结果表={}
        自身.已发出=set()
        自身.树表={}
        for 节点 in 节点列:
            if isinstance(节点,工具块) and 节点.已结算:
                自身.结果表[节点.调用标识]=节点
            elif isinstance(节点,助手节点):
                for 块 in 节点.块列:
                    if isinstance(块,dict) and 块.get('kind')=='tool-call':
                        自身.已发出.add(块.get('callId'))
        自身.树表=dict(自身.结果表)
        for 调用 in 运行中:
            自身.树表[调用.调用标识]=调用
        自身.开始表={}
        for 结果 in 自身.结果表.values():
            起点=轨迹时长工具.有限时间(结果.调用时刻)
            if 起点 is not None:
                自身.开始表[结果.调用标识]=起点
        for 调用 in 运行中:
            if 调用.时刻 is None or 调用.已结算:
                continue
            起点=轨迹时长工具.有限时间(调用.时刻)
            if 起点 is not None:
                自身.开始表[调用.调用标识]=起点

    def 结果于(自身,调用标识:object)->工具块|None:
        '这次调用的已结算结果；没有则 None'
        return 自身.结果表.get(调用标识)

    def 起于(自身,调用标识:object)->object|None:
        '这次调用真正开始的纪元毫秒'
        return 自身.开始表.get(调用标识)

    def 树于(自身,调用标识:object)->工具块|None:
        '这次调用的根块，用来取子调用'
        return 自身.树表.get(调用标识)


class 布局展开:
    '把一条助手消息、一次子分派或一棵调用树摊成账本格'
    @staticmethod
    def 展开助手(节点:助手节点,起始下标:int,上一绝对:object,索引:工具索引,流式:bool=False,计时:助手指标|None=None)->tuple:
        '把一条助手消息摊成消息格加若干工具格'
        块列=节点.块列
        if 流式 and len(块列)==0:
            return ()
        记录起点=轨迹时长工具.有限时间(None if 计时 is None else 计时.步开始时间)
        if 流式:
            消息时长=None
            节点绝对=None
        else:
            消息时长=轨迹时长工具.秒差(
                节点.时刻,记录起点 if 记录起点 is not None else 上一绝对,
            )
            节点绝对=轨迹时长工具.有限时间(节点.时刻)
        消息格=账本格.助手格(
            起始下标,节点.回合,节点.步号,节点.序号,节点.时刻,块列,
            节点.用量,计时,节点.打断,消息时长,
        )
        输出=[已铺格(格=消息格)]
        下标=消息格.序号

        #每个工具调用再接一格，有结果就挂上输出
        for 块 in 块列:
            if not isinstance(块,dict) or 块.get('kind')!='tool-call':
                continue
            调用标识=块.get('callId')
            结果=索引.结果于(调用标识)
            if 流式 or 结果 is None:
                工具时长=None
            else:
                工具时长=轨迹时长工具.秒差(结果.时刻,结果.调用时刻)
            调用绝对=索引.起于(调用标识)
            调用=索引.树于(调用标识)
            格=账本格.工具调用格(
                下标+1,'tool',调用标识,块.get('name'),块.get('argsRaw') or '',
                块.get('name') or '',
            )
            下标=格.序号
            格=格.换时间秒(工具时长,调用绝对).附绝对(调用绝对)
            if 结果 is not None:
                格=格.附结果(结果.结果格(格.序号,'tool'))
            输出.append(已铺格(
                格=格,子调用=() if 调用 is None else 调用.子调用,
            ))
        return tuple(输出)

    @staticmethod
    def 展开子调用(子调用列表:tuple|list,起始下标:int)->tuple:
        '一次父调用的子分派格。运行中没有时长'
        if not 子调用列表:
            return ()
        输出=[]
        下标=起始下标

        #准备中的子调用先跳过；已结算的带上输出和时长
        for 子 in 子调用列表:
            if not 子.已结算 and 子.时刻 is None:
                continue
            工具名=子.显示名()
            if 子.已结算:
                绝对=轨迹时长工具.有限时间(子.调用时刻 if 子.调用时刻 is not None else 子.时刻)
            else:
                绝对=轨迹时长工具.有限时间(子.时刻)
            格=账本格.工具调用格(下标+1,'subtool',子.调用标识,工具名,'','')
            下标=格.序号
            if 子.已结算:
                摘要=子.结果摘要()
                if 子.名称 is not None:
                    格=格.附调用(子.名称,子.参数原文 or '')
                elif 摘要 is not None:
                    格=格.换列表文字(摘要.文本,摘要.预览)
                格=格.换时间秒(
                    轨迹时长工具.秒差(子.时刻,子.调用时刻),
                    轨迹时长工具.有限时间(子.调用时刻),
                )
                格=格.附结果(子.结果格(格.序号,'subtool'))
            else:
                格=格.换时间秒(None,轨迹时长工具.有限时间(子.时刻))
            输出.append(已铺格(格=格))
            for 孩子 in 布局展开.展开子调用(子.子调用,下标):
                输出.append(孩子)
                下标=孩子.格.序号
        return tuple(输出)

    @staticmethod
    def 带子调用(已铺列表:tuple)->tuple:
        '把每个工具格的嵌套子调用插到它后面并重排下标'
        if not any(len(项.子调用)>0 for 项 in 已铺列表):
            return 已铺列表
        输出=[]
        下标=已铺列表[0].格.序号-1 if len(已铺列表)>0 else 0
        for 已铺 in 已铺列表:
            下标+=1
            格=已铺.格.换序号(下标)
            输出.append(已铺格(格=格))
            for 子 in 布局展开.展开子调用(已铺.子调用,下标):
                输出.append(子)
                下标=子.格.序号
        return tuple(输出)


class 布局条目:
    '把快照里的系统提示、事件节点、压缩与请求合成按锚点排序的条目'
    @staticmethod
    def 组成(快照:轨迹快照)->tuple:
        '已经有助手步、流式或运行中调用的步，不再单独铺请求行'
        已代表=set()
        for 节点 in 快照.事件节点:
            if isinstance(节点,助手节点) and 节点.步号 is not None and 节点.步号>0:
                已代表.add(布局条目.步键(节点.回合,节点.步号))
        流式=快照.流式
        if 流式 is not None and 流式.步号>0:
            已代表.add(布局条目.步键(流式.回合,流式.步号))
        for 调用 in 快照.运行中:
            if 调用.步号 is not None and 调用.步号>0:
                已代表.add(布局条目.步键(调用.回合,调用.步号))

        #系统提示、节点、压缩、提示变更，以及没被代表的助手请求，按锚点排
        条目=[]
        for 提示 in 快照.系统提示:
            if not isinstance(提示,dict):
                continue
            条目.append(系统条目(
                序号=提示.get('seq'),
                提示=提示.get('text'),
                变更={
                    'seq':提示.get('seq'),'time':提示.get('time'),
                    'kind':'system' if 提示.get('update') else 'initial',
                },
            ))
        for 下标,节点 in enumerate(快照.事件节点):
            条目.append(节点条目(序号=节点.序号,节点=节点,下标=下标))
        for 请求 in 快照.请求列:
            if 请求.是否压缩:
                条目.append(压缩条目(序号=请求.起始序号,请求=请求))
        for 请求 in 快照.请求列:
            if 请求.是否压缩 or 请求.提示变更 is None or 请求.提示 is None:
                continue
            条目.append(系统条目(
                序号=请求.提示变更.get('seq'),
                变更=请求.提示变更,
                请求=请求,
            ))
        for 请求 in 快照.请求列:
            if 请求.是否压缩 or 请求.步键() in 已代表:
                continue
            条目.append(请求条目(序号=请求.起始序号,请求=请求))
        条目.sort(key=布局条目.排序键)
        return tuple(条目)

    @staticmethod
    def 步键(回合:object,步号:object)->str:
        'NUL 分隔回合与步'
        return str(回合)+'\u0000'+str(步号)

    @staticmethod
    def 排序键(条目:object)->object:
        '初始系统提示排最前，其余按序号'
        if isinstance(条目,系统条目) and 条目.变更.get('kind')=='initial':
            return float('-inf')
        return 布局条目工具.序号(条目)
