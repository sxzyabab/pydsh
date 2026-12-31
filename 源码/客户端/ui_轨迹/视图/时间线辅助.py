'时间线的比例区间、提示文字与两件小控件'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy from pywebbridge.元素 import button,div,span
lazy from ..支撑.轨迹记录 import 时长格式,轨迹时长工具,账本格,助手指标
lazy from .样式_轨迹时间线 import 样式模块

__all__=[
    '时间区间','时间线区间工具','时间线明细','时间线提示','车道标签','更早历史按钮',
]

最小拖动像素=3
最小缩放操作数=4
种类名=frozendict({
    'system':'系统','user':'用户','context':'上下文','compacted':'已压缩',
    'message':'助手','tool':'工具','subtool':'子工具',
})


@dataclass(frozen=True)
class 时间区间:
    '一段起点和终点。整份替换'
    起点:object
    终点:object


class 时间线区间工具:
    '比例与区间之间的换算'
    @staticmethod
    def 钳制比例(值:object)->object:
        '把比例钳到单位区间'
        return min(1,max(0,值))

    @staticmethod
    def 有序区间(左:object,右:object)->时间区间:
        '保证起点不晚于终点'
        if 左<=右:
            return 时间区间(起点=左,终点=右)
        return 时间区间(起点=右,终点=左)

    @staticmethod
    def 居中区间(中心:object,宽度:object,最小:object,最大:object)->时间区间:
        '以中心铺开宽度，钳在最小和最大之间'
        钳宽=min(最大-最小,max(0,宽度))
        起点=min(max(中心-钳宽/2,最小),最大-钳宽)
        return 时间区间(起点=起点,终点=起点+钳宽)

    @staticmethod
    def 区间比例(区间:时间区间,起点:object,时长:object,最小:object,最大:object)->时间区间:
        '把投影选区换成相对当前域的比例区间'
        界=时间线区间工具.有序区间(
            min(最大,max(最小,区间.起点)),min(最大,max(最小,区间.终点)),
        )
        return 时间区间(起点=(界.起点-起点)/时长,终点=(界.终点-起点)/时长)


class 时间线明细:
    '一条记录的提示明细：时长、起点与首 token 解码'
    @staticmethod
    def 助手计时(指标:助手指标|None)->dict:
        '有完整计时则返回首 token 和解码毫秒'
        if 指标 is None:
            return {}
        明细=指标.计时明细()
        if len(明细)==0:
            return {}
        return {'ttftMs':明细[0],'decodingMs':明细[1]}

    @staticmethod
    def 记录(格:账本格)->dict:
        '从一格合成提示用明细'
        明细={}
        if 格.时间秒 is not None:
            明细['durationMs']=max(0,格.时间秒*1000)
        if 格.开始于 is not None:
            明细['startedAt']=格.开始于
        明细.update(时间线明细.助手计时(格.指标))
        return 明细


class 时间线提示:
    '一条记录悬停时的多行提示'
    @staticmethod
    def 文字(种类:object,明细:dict|None)->str:
        '种类标题、起止时刻和首 token、解码'
        标题=种类名.get(种类,种类)
        if 明细 is None:
            return 标题
        范围=None
        if 明细.get('startedAt') is not None:
            if 明细.get('durationMs') is None:
                范围='开始于 '+轨迹时长工具.记录时刻(明细['startedAt'])
            else:
                范围=(
                    轨迹时长工具.记录时刻(明细['startedAt'])+' → '
                    +轨迹时长工具.记录时刻(明细['startedAt']+明细['durationMs'])
                )
        计时=None
        if 明细.get('ttftMs') is not None and 明细.get('decodingMs') is not None:
            计时=(
                '首 token '+时长格式.毫秒(明细['ttftMs'])
                +' · 解码 '+时长格式.毫秒(明细['decodingMs'])
            )
        时间=' · '.join(
            项 for 项 in (
                None if 明细.get('durationMs') is None else '总计 '+时长格式.毫秒(明细['durationMs']),
                计时,
            ) if 项
        )
        return '\n'.join(项 for 项 in (标题,范围,时间) if 项 not in (None,''))


class 车道标签(div):
    '输入、模型、工具三道的名字，不进无障碍树'
    def __init__(自身):
        super().__init__(
            {'class':'labels','data-dsh-css':样式模块,'aria-hidden':'true'},
            *[span({},文字) for 文字 in ('输入','模型','工具')],
        )


class 更早历史按钮(button):
    '加载更早历史的省略按钮。悬停说明由浏览器按 aria-label 给'
    def __init__(自身,加载中:object,可加载:bool,进入:可调用,挡住:可调用,点击回调:可调用):
        super().__init__({
            'type':'button',
            'class':'earlierHistory',
            'data-dsh-css':样式模块,
            'data-earlier-history':'',
            'aria-label':'正在加载更早的历史…' if 加载中 else '加载更早的历史',
            '指针进入时':进入,
            '指针移动时':挡住,
            '指针按下时':挡住,
            '被点击时':点击回调,
            'data-loading':'true' if 加载中 else None,
            'aria-disabled':'true' if (加载中 or 可加载 is False) else None,
        },'…')
