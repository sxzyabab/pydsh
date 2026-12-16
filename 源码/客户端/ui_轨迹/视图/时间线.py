import math
from dataclasses import dataclass as 数据类
from ..支撑.轨迹记录 import 格式化毫秒时长#毫秒标签

__all__=['格式化时间线偏移','派生轨迹时间线','轨迹时间线焦点下标']


@数据类(frozen=True)
class 时间线跨度:
    '一条记录投影到时间线上的位置。出错只决定条上的错误标记'
    起点:object
    终点:object
    下标:object
    出错:object
    种类:object
    标签:object
    车道:object


@数据类(frozen=True)
class 轮次界:
    '一轮在投影时间上的边界'
    回合:object
    时刻:object


@数据类(frozen=True)
class 时间线模型:
    '整条时间线的起止、跨度和轮次界'
    起点:object
    终点:object
    跨度列:list
    轮次界列:list


@数据类(frozen=True)
class 定时轮:
    '时长模式下还没扣掉空闲的一轮'
    回合:object
    原始跨度:list


def 格式化时间线偏移(毫秒):
    '把时间线时长格式化成整毫秒标签'
    return 格式化毫秒时长(毫秒)

def 车道于(种类):
    '工具与子工具走第 2 道；消息与压缩块走第 1 道；其余走第 0 道'
    if 种类 in ('tool','subtool'):
        return 2
    if 种类 in ('message','compacted'):
        return 1
    return 0

def 有限(值):
    '有限数才可投影'
    return 值 is not None and not isinstance(值,bool) and isinstance(值,(int,float)) and math.isfinite(值)

def 派生轨迹时间线(轮次列表,模式='sequence'):
    '按记录时间或等宽操作投影；没有可见记录时为 None'
    #duration 与 actual 按真实起止投影，duration 再吃掉空闲
    if 模式!='sequence':
        实际时长=模式 in ('duration','actual')#保留各段真实长度
        压缩空闲=模式=='duration'#去掉空闲间隙
        定时轮次=[]
        for 轮次 in 轮次列表:
            原始跨度=[]
            for 组 in 轮次['groups']:
                for 格 in 组['cells']:
                    if 格.get('requestOnly'):
                        continue
                    if not 有限(格.get('startedAt')):
                        continue
                    时长毫秒=max(0,格['timeSeconds']*1000) if 有限(格.get('timeSeconds')) else 0
                    原始跨度.append(时间线跨度(
                        起点=格['startedAt'],
                        终点=格['startedAt']+时长毫秒,
                        下标=格['index'],
                        出错=格.get('isError'),
                        种类=格['kind'],
                        标签=格.get('text') or '',
                        车道=车道于(格['kind']),
                    ))
            if len(原始跨度)>0:
                定时轮次.append(定时轮(回合=轮次['turn'],原始跨度=原始跨度))
        全部原始=[]
        for 轮次 in 定时轮次:
            全部原始.extend(轮次.原始跨度)
        if len(全部原始)==0:
            return None
        已去掉={}
        累计去掉=0
        覆盖到=None

        def 起止(项):
            '空闲裁剪按起点再终点'
            return (项.起点,项.终点)

        for 跨度 in sorted(全部原始,key=起止):
            if 压缩空闲 and 覆盖到 is not None and 跨度.起点>覆盖到:
                累计去掉+=跨度.起点-覆盖到
            已去掉[id(跨度)]=累计去掉
            覆盖到=跨度.终点 if 覆盖到 is None else max(覆盖到,跨度.终点)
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
            跨度列=跨度列表,
            轮次界列=轮次边界,
        )
    #序号模式一格宽 1，轮次边界落在该轮第一格
    跨度列表=[]
    轮次边界=[]
    for 轮次 in 轮次列表:
        格子=[]
        for 组 in 轮次['groups']:
            for 格 in 组['cells']:
                if not 格.get('requestOnly'):
                    格子.append(格)
        if len(格子)==0:
            continue
        if 轮次['turn'] is not None:
            轮次边界.append(轮次界(回合=轮次['turn'],时刻=len(跨度列表)))
        起点=len(跨度列表)
        for 偏移,格 in enumerate(格子):
            跨度列表.append(时间线跨度(
                起点=起点+偏移,
                终点=起点+偏移+1,
                下标=格['index'],
                出错=格.get('isError'),
                种类=格['kind'],
                标签=格.get('text') or '',
                车道=车道于(格['kind']),
            ))
    if len(跨度列表)==0:
        return None
    return 时间线模型(
        起点=0,
        终点=len(跨度列表),
        跨度列=跨度列表,
        轮次界列=轮次边界,
    )

def 轨迹时间线焦点下标(轮次列表,区间,模式='sequence'):
    '找出闭区间选区内任一时刻处于活动的记录'
    模型=派生轨迹时间线(轮次列表,模式)
    if 模型 is None:
        return set()
    return set(
        跨度.下标
        for 跨度 in 模型.跨度列
        if 跨度.起点<=区间.终点 and 跨度.终点>=区间.起点
    )
