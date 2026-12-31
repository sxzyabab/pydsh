'近期麦克风振幅。动画按固定间隔推进，刷新时整棵 svg 一次交出'
from __future__ import annotations
lazy from pywebbridge.元素.SVG import svg#整图一次收进竖线
lazy from ...客户端.ui_基础界面组件 import line#竖线用图标库转出的矢量标签
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...工具.线程调度 import 线程调度器#振幅推进走进程内定时堆
lazy from .样式_语音输入 import 样式模块,所有样式

__all__=['波形图']

条数=80#历史条数


class 波形线(line):
    '一帧里的一根竖线。上下两段以中线 20 对称'
    def __init__(自身,横坐标:object,高度:object,透明度:object):
        '高度是半长，颜色跟着 currentColor'
        super().__init__({
            'x1':str(横坐标),'x2':str(横坐标),
            'y1':str(20-高度),'y2':str(20+高度),
            'stroke':'currentColor','stroke-width':'3',
            'stroke-linecap':'round',
            'opacity':str(透明度),
        })


class 波形图(组件):
    '画出最近测到的电平。没有声音时保持点状基线'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '记下份额，历史从静音开始'
        super().__init__(属性)
        自身.条列=[0]*条数#最右一格是最新电平
        自身.采集=None
        自身.计时=None

    def 渲染(自身)->object:
        '每格的电平决定这一根线段的上下端。换了采集就清历史，不沿用上一只麦克风的电平'
        采集=自身.属性.get('recording')
        if 采集 is not 自身.采集:
            自身.采集=采集
            自身.条列=[0]*条数
        #计时只排一次，每 50 毫秒把振幅推进一格
        if 自身.计时 is None:
            自身.计时=线程调度器.排间隔(50,自身.推进)
        线列=[]
        左序=0
        while 左序<条数:
            高度=1+min(1,自身.条列[条数-1-左序]*5)*17#1 到 18
            线列.append(波形线(左序*8+4,高度,0.25+左序/120))
            左序=左序+1
        return svg({
            'class':'waveform','data-dsh-css':样式模块,
            'viewBox':'0 0 640 40','preserveAspectRatio':'none',
            'role':'img','aria-label':自身.属性.get('label') or '',
        },*线列)

    def 推进(自身):
        '把当前振幅推入最右一格，其余向左移'
        录音=自身.属性.get('recording')
        下一=0#没有采集就是静音
        if 录音 is not None:
            下一=录音.振幅()
        条列=自身.条列
        序号=0
        while 序号<len(条列):
            先前=条列[序号]
            条列[序号]=下一
            下一=先前
            序号=序号+1
        自身.刷新()

    def 拆除(自身):
        '停掉推进，再走基类拆除'
        if 自身.计时 is not None:
            自身.计时()
            自身.计时=None
        super().拆除()
