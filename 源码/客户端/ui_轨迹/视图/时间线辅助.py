import math
from dataclasses import dataclass as 数据类
from datetime import datetime
from pywebbridge.元素 import button,div,span
from .时间线 import 格式化时间线偏移#投影
from .样式_轨迹时间线 import 样式模块

@数据类(frozen=True)
class 时间区间:
    '一段起点和终点。整份替换'
    起点:object
    终点:object

__all__=[
    '钳制比例','有序区间','居中区间','区间比例','格式化记录时刻',
    '助手计时明细','时间线记录明细','时间线提示文字','车道标签','更早历史钮',
]

最小拖动像素=3
最小缩放操作数=4
边平移区比例=0.08
边平移步进比例=0.025
最大边平移像素=32
时间线提示延迟毫秒=500
种类名={
    'system':'系统','user':'用户','context':'上下文','compacted':'已压缩',
    'message':'助手','tool':'工具','subtool':'子工具',
}

def 钳制比例(值):
    '把比例钳到单位区间'
    return min(1,max(0,值))

def 有序区间(左,右):
    '保证起点不晚于终点'
    if 左<=右:
        return 时间区间(起点=左,终点=右)
    return 时间区间(起点=右,终点=左)

def 居中区间(中心,宽度,最小,最大):
    '以中心铺开宽度，钳在最小和最大之间'
    钳宽=min(最大-最小,max(0,宽度))
    起点=min(max(中心-钳宽/2,最小),最大-钳宽)
    return 时间区间(起点=起点,终点=起点+钳宽)

def 区间比例(区间,起点,时长,最小,最大):
    '把投影选区换成相对当前域的比例区间'
    界=有序区间(min(最大,max(最小,区间.起点)),min(最大,max(最小,区间.终点)))
    return 时间区间(起点=(界.起点-起点)/时长,终点=(界.终点-起点)/时长)

def 格式化记录时刻(时间戳):
    '把毫秒时间戳格式成本地时刻'
    时刻=datetime.fromtimestamp(时间戳/1000)
    return 时刻.strftime('%H:%M:%S')+'.'+str(时刻.microsecond//1000).zfill(3)

def 助手计时明细(指标):
    '有完整计时则返回首 token 和解码毫秒'
    if not isinstance(指标,dict) or not 指标.get('timingRecorded'):
        return {}
    开始=指标.get('stepStartTime')
    首=指标.get('firstTokenTime')
    完成=指标.get('completedTime')
    if not all(isinstance(项,(int,float)) and not isinstance(项,bool) and math.isfinite(项) for 项 in (开始,首,完成)):
        return {}
    if 首<开始 or 完成<首:
        return {}
    return {'ttftMs':首-开始,'decodingMs':完成-首}

def 时间线记录明细(格):
    '从格子合成提示用明细'
    明细={}
    if isinstance(格.get('timeSeconds'),(int,float)) and not isinstance(格.get('timeSeconds'),bool) and math.isfinite(格['timeSeconds']):
        明细['durationMs']=max(0,格['timeSeconds']*1000)
    if isinstance(格.get('startedAt'),(int,float)) and not isinstance(格.get('startedAt'),bool) and math.isfinite(格['startedAt']):
        明细['startedAt']=格['startedAt']
    明细.update(助手计时明细(格.get('assistantMetrics')))
    return 明细

def 时间线提示文字(种类,明细):
    '种类标题、起止时刻和首 token、解码'
    标题=种类名.get(种类,种类)
    if 明细 is None:
        return 标题
    段=[]
    if 明细.get('durationMs') is not None:
        段.append('总计 '+格式化时间线偏移(明细['durationMs']))
    if 明细.get('startedAt') is not None:
        if 明细.get('durationMs') is None:
            范围='开始于 '+格式化记录时刻(明细['startedAt'])
        else:
            范围=格式化记录时刻(明细['startedAt'])+' → '+格式化记录时刻(明细['startedAt']+明细['durationMs'])
    else:
        范围=None
    if 明细.get('ttftMs') is not None and 明细.get('decodingMs') is not None:
        计时='首 token '+格式化时间线偏移(明细['ttftMs'])+' · 解码 '+格式化时间线偏移(明细['decodingMs'])
    else:
        计时=None
    时间=' · '.join(项 for 项 in (None if 明细.get('durationMs') is None else '总计 '+格式化时间线偏移(明细['durationMs']),计时) if 项)
    return '\n'.join(项 for 项 in (标题,范围,时间) if 项 not in (None,''))

class 车道标签(div):
    '输入、模型、工具三道的名字，不进无障碍树'
    def __init__(自身):
        super().__init__(
            {'class':'labels','data-dsh-css':样式模块,'aria-hidden':'true'},
            *[span({},文字) for 文字 in ('输入','模型','工具')],
        )


class 更早历史钮(button):
    '加载更早历史的省略按钮。悬停说明由浏览器按 aria-label 给'
    def __init__(自身,加载中,可加载,进入,挡住,点击回调):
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
