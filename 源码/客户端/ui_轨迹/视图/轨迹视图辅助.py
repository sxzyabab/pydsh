'历史分页、搜索索引节流与请求编号'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..支撑.轨迹记录 import 请求行,运行态
lazy from ..支撑.轨迹节点 import 助手节点
lazy from ....工具.线程调度 import 线程调度器#搜索节流走进程内定时堆
lazy from .视图投影 import 视图投影#用量累计
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..支撑.轨迹记录 import 请求记录,轨迹用量
    from ..支撑.轨迹节点 import 轨迹快照

__all__=['请求位','历史页节点数','搜索节流毫秒','实际时长存储','轨迹视图辅助']

历史页节点数=50
搜索节流毫秒=3000


@dataclass(frozen=True)
class 请求位:
    '按序号排的请求和对应助手节点'
    序号:object
    请求:object
    节点:object


class 实际时长存储:
    '轨迹按实测时长还是等宽绘制。这个开关只属于本页，写入即广播'
    def __init__(自身,上下文:上下文):
        '记下广播用的上下文，开关先关着'
        自身.上下文=上下文
        自身.值=False

    def 读快照(自身)->bool:
        '当前开关。两次变化之间是同一个布尔'
        return 自身.值

    def 设(自身,新取值:object):
        '写入开关并广播'
        自身.值=新取值 is True
        自身.上下文.广播('trajectory/duration-changed')


class 轨迹视图辅助:
    '历史分页、搜索索引节流与请求编号'
    def _尾下标(自身,节点列:tuple)->int:
        '历史尾序号在当前节点里的位置'
        return 自身._末个不大于(节点列,自身.历史尾序号)

    def _末个不大于(自身,节点列:tuple,序号:object)->int:
        '最后一个序号不大于序号的下标'
        下标=-1
        for 位,节点 in enumerate(节点列):
            if (节点.序号 or 0)<=序号:
                下标=位
        return 下标

    def 加载更早回调(自身,内存里还有:object)->可调用:
        '给子组件一个不带参数的加载钩子'
        def 加载()->bool:
            '再要一页更早历史'
            return 自身._加载更早(内存里还有)
        return 加载

    def _加载更早(自身,内存里还有:object)->bool:
        '先吃已在内存的前缀，没有再向会话要一页'
        if not 内存里还有:
            加载=自身.属性.get('loadOlder')
            if not callable(加载) or not 加载():
                return False
        自身.历史节点限额+=历史页节点数
        自身.刷新()
        return True

    def _同步索引(自身,搜索布局:tuple):
        '第一次立刻索引，之后按上游间隔节流'
        if not 自身.索引已初始化:
            自身.索引已初始化=True
            if 自身.索引.更新(搜索布局):
                自身.索引修订+=1
            return
        if 自身.索引定时 is not None:
            return

        def 到点():
            '节流到点后按最新布局更新索引'
            自身.索引定时=None
            if 自身.索引.更新(搜索布局):
                自身.索引修订+=1
                自身.刷新()
        自身.索引定时=线程调度器.排期(搜索节流毫秒,到点)

    @staticmethod
    def 按步键(回合:object,步号:object)->str:
        '回合与步号合成对齐键'
        return str(回合)+'\u0000'+str(步号)

    def _请求编号(自身,快照:轨迹快照)->tuple:
        '按出现顺序给助手请求和压缩请求编号，并累计用量'
        按步助手={}
        for 节点 in 快照.事件节点:
            if isinstance(节点,助手节点) and 节点.步号 is not None and 节点.步号>0:
                按步助手[轨迹视图辅助.按步键(节点.回合,节点.步号)]=节点
        按步请求={}
        for 请求 in 快照.请求列:
            if not 请求.是否压缩:
                按步请求[轨迹视图辅助.按步键(请求.回合,请求.步号)]=请求

        #按开始序号排序；没有对应请求的助手步也插进去
        有序=[]
        for 请求 in 快照.请求列:
            节点=None
            if not 请求.是否压缩:
                节点=按步助手.get(轨迹视图辅助.按步键(请求.回合,请求.步号))
            有序.append(请求位(序号=请求.起始序号 or 0,请求=请求,节点=节点))
        for 键,节点 in 按步助手.items():
            if 键 not in 按步请求:
                有序.append(请求位(序号=节点.序号 or 0,请求=None,节点=节点))
        有序.sort(key=轨迹视图辅助.按序号)

        #普通请求写成一步一行并累计用量；压缩请求单独成组
        编号=[]
        累计=None
        for 位,项 in enumerate(有序):
            累计,行=轨迹视图辅助.编一行(项,位,累计)
            if 行 is not None:
                编号.append(行)
        return tuple(编号)

    @staticmethod
    def 按序号(项:请求位)->object:
        '排序键：开始序号'
        return 项.序号

    @staticmethod
    def 编一行(项:请求位,位:int,累计:轨迹用量|None)->tuple:
        '一条请求行与它之后的累计用量。回合或步号定不下来时不编行'
        请求=项.请求
        节点=项.节点
        用量=None
        if 请求 is not None:
            用量=请求.用量
        elif 节点 is not None:
            用量=节点.用量
        累计=视图投影.加用量(累计,用量)
        if 请求 is not None and 请求.是否压缩:
            return 累计,轨迹视图辅助.压缩行(项,位,用量,累计)
        return 累计,轨迹视图辅助.助手行(项,位,用量,累计)

    @staticmethod
    def 助手行(项:请求位,位:int,用量:轨迹用量|None,累计:轨迹用量|None)->请求行|None:
        '一条助手请求行。没有配对的请求记录时按助手节点推字段'
        请求=项.请求
        节点=项.节点
        if 请求 is not None:
            回合=请求.回合
            步号=请求.步号
        elif 节点 is not None:
            回合=节点.回合
            步号=节点.步号
        else:
            return None
        if 回合 is None or 步号 is None:
            return None
        if 请求 is not None:
            return 请求行(
                序号=项.序号,回合=回合,步号=步号,编号=位+1,请求=请求,
                状态=请求.状态,开始于=请求.开始于,完成于=请求.完成于,
                错误=请求.错误,错误码=请求.错误码,结果序号=请求.结果序号,
                提供方=请求.提供方,模型=请求.模型,请求选项=请求.请求选项,
                用量=用量,累计用量=累计,
            )
        return 请求行(
            序号=项.序号,回合=回合,步号=步号,编号=位+1,
            状态=轨迹视图辅助.行状态(请求,节点),
            完成于=节点.时刻,结果序号=节点.序号,
            提供方=节点.提供方,模型=节点.模型,请求选项=节点.请求选项,
            用量=用量,累计用量=累计,
        )

    @staticmethod
    def 行状态(请求:请求记录|None,节点:助手节点|None)->str:
        '请求自己的状态；没有请求时按助手节点是否被打断推'
        if 请求 is not None:
            return 请求.状态
        if 节点 is not None and 节点.打断:
            return 运行态.错误
        return 运行态.完成

    @staticmethod
    def 压缩行(项:请求位,位:int,用量:轨迹用量|None,累计:轨迹用量|None)->请求行|None:
        '一次压缩请求单独成组。没有请求时不编行'
        请求=项.请求
        if 请求 is None:
            return None
        return 请求行(
            序号=请求.起始序号,回合=请求.回合,步号=0,编号=位+1,请求=请求,
            状态=请求.状态,开始于=请求.开始于,完成于=请求.完成于,
            错误=请求.错误,错误码=请求.错误码,
            结果序号=None if 请求.状态==运行态.等待 else 请求.起始序号,
            提供方=请求.提供方,模型=请求.模型,请求选项=请求.请求选项,
            用量=用量,累计用量=累计,
        )

    def 折行标签(自身,属性:dict)->object:
        'JSON 折行开关的展示标签'
        折行=属性.get('jsonStringWrapping')
        if not isinstance(折行,dict):
            return 折行
        改=dict(折行)
        改['label']='自动换行'
        return 改
