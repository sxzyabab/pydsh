'时间线投影：把轮次账本摊成时间线上的跨度与轮次边界'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from ....基础设施.通用工具 import 是否有限数
lazy from ..支撑.轨迹记录 import 账本格,账本轮次
lazy from .时间线辅助 import 时间区间

__all__=[
    '时间线跨度','轮次界','时间线模型','时间线投影',
]


@dataclass(frozen=True)
class 时间线跨度:
    '一条记录投影到时间线上的位置。出错只决定条上的错误标记'
    起点:object
    终点:object
    下标:object
    出错:object
    种类:object
    标签:object
    车道:object


@dataclass(frozen=True)
class 轮次界:
    '一轮在投影时间上的边界'
    回合:object
    时刻:object


@dataclass(frozen=True)
class 时间线模型:
    '整条时间线的起止、跨度和轮次界'
    起点:object
    终点:object
    跨度列:tuple
    轮次界列:tuple


@dataclass(frozen=True)
class 定时轮:
    '时长模式下还没扣掉空闲的一轮'
    回合:object
    原始跨度:tuple


class 时间线投影:
    '按记录时间或等宽操作把轮次摊成时间线'
    @staticmethod
    def 车道于(种类:object)->int:
        '工具与子工具走第 2 道；消息与压缩块走第 1 道；其余走第 0 道'
        if 种类 in ('tool','subtool'):
            return 2
        if 种类 in ('message','compacted'):
            return 1
        return 0

    @staticmethod
    def 跨度于(格:账本格,起点:object,终点:object)->时间线跨度:
        '一条格在时间线上的跨度'
        return 时间线跨度(
            起点=起点,
            终点=终点,
            下标=格.序号,
            出错=格.出错,
            种类=格.种类,
            标签=格.文本 or '',
            车道=时间线投影.车道于(格.种类),
        )

    @staticmethod
    def 定时轮(轮次列:tuple)->list:
        '只留有起点时间的格，按轮次归堆'
        定时轮次=[]
        for 轮次 in 轮次列:
            原始跨度=[]
            for 格 in 轮次.格列():
                if 格.只请求:
                    continue
                if not 是否有限数(格.开始于):
                    continue
                时长毫秒=max(0,格.时间秒*1000) if 是否有限数(格.时间秒) else 0
                原始跨度.append(时间线投影.跨度于(格,格.开始于,格.开始于+时长毫秒))
            if len(原始跨度)>0:
                定时轮次.append(定时轮(回合=轮次.回合,原始跨度=tuple(原始跨度)))
        return 定时轮次

    @staticmethod
    def 裁剪空闲(定时轮次:list,压缩空闲:bool)->dict:
        '按起点再终点扫一遍，累计每一段被剪掉的时间'
        全部原始=[]
        for 轮次 in 定时轮次:
            全部原始.extend(轮次.原始跨度)
        已去掉={}
        累计去掉=0
        覆盖到=None
        for 跨度 in sorted(全部原始,key=时间线投影.起止):
            if 压缩空闲 and 覆盖到 is not None and 跨度.起点>覆盖到:
                累计去掉+=跨度.起点-覆盖到
            已去掉[id(跨度)]=累计去掉
            覆盖到=跨度.终点 if 覆盖到 is None else max(覆盖到,跨度.终点)
        return 已去掉

    @staticmethod
    def 起止(项:时间线跨度)->tuple:
        '空闲裁剪按起点再终点'
        return (项.起点,项.终点)

    @staticmethod
    def 按时长(轮次列:tuple,模式:str)->时间线模型|None:
        'duration 与 actual 按真实起止投影，duration 再吃掉空闲'
        实际时长=模式 in ('duration','actual')#保留各段真实长度
        压缩空闲=模式=='duration'#去掉空闲间隙
        定时轮次=时间线投影.定时轮(轮次列)
        if len(定时轮次)==0:
            return None
        已去掉=时间线投影.裁剪空闲(定时轮次,压缩空闲)
        跨度列表=[]
        轮次边界=[]
        for 轮次 in 定时轮次:
            投影=[]
            for 跨度 in 轮次.原始跨度:
                偏移=已去掉.get(id(跨度),0)
                终点=跨度.终点 if 实际时长 else 跨度.起点
                投影.append(时间线跨度(
                    起点=跨度.起点-偏移,
                    终点=终点-偏移,
                    下标=跨度.下标,
                    出错=跨度.出错,
                    种类=跨度.种类,
                    标签=跨度.标签,
                    车道=跨度.车道,
                ))
            跨度列表.extend(投影)
            if 轮次.回合 is not None:
                轮次边界.append(轮次界(
                    回合=轮次.回合,
                    时刻=min(项.起点 for 项 in 投影),
                ))
        return 时间线模型(
            起点=min(项.起点 for 项 in 跨度列表),
            终点=max(项.终点 for 项 in 跨度列表),
            跨度列=tuple(跨度列表),
            轮次界列=tuple(轮次边界),
        )

    @staticmethod
    def 按序号(轮次列:tuple)->时间线模型|None:
        '序号模式一格宽 1，轮次边界落在该轮第一格'
        跨度列表=[]
        轮次边界=[]
        for 轮次 in 轮次列:
            格子=[格 for 格 in 轮次.格列() if not 格.只请求]
            if len(格子)==0:
                continue
            if 轮次.回合 is not None:
                轮次边界.append(轮次界(回合=轮次.回合,时刻=len(跨度列表)))
            起点=len(跨度列表)
            for 偏移,格 in enumerate(格子):
                跨度列表.append(时间线投影.跨度于(格,起点+偏移,起点+偏移+1))
        if len(跨度列表)==0:
            return None
        return 时间线模型(
            起点=0,
            终点=len(跨度列表),
            跨度列=tuple(跨度列表),
            轮次界列=tuple(轮次边界),
        )

    @staticmethod
    def 派生(轮次列:tuple,模式:str='sequence')->时间线模型|None:
        '按记录时间或等宽操作投影；没有可见记录时为 None'
        if 模式!='sequence':
            return 时间线投影.按时长(轮次列,模式)
        return 时间线投影.按序号(轮次列)

    @staticmethod
    def 焦点下标(轮次列:tuple,区间:时间区间,模式:str='sequence')->set:
        '找出闭区间选区内任一时刻处于活动的记录'
        模型=时间线投影.派生(轮次列,模式)
        if 模型 is None:
            return set()
        return set(
            跨度.下标
            for 跨度 in 模型.跨度列
            if 跨度.起点<=区间.终点 and 跨度.终点>=区间.起点
        )
