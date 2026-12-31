'报告时间轴。每一层一列，块的位置按墙钟'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div
lazy from .ui_时间刻度 import 时间刻度
lazy from ..策略.周期 import 周期工具
lazy from ..样式_时间线 import 样式模块

__all__=['日程视图']


class 报告块(button):
    '时间轴上的一个报告块。顶与高按这一轮刻度算'
    def __init__(自身,文字:str,来源:str,按下:可调用,顶:int|float,高:int|float):
        '位置由调用方从时间刻度取得'
        super().__init__({
            'type':'button',
            'class':'timeline-block',
            'data-dsh-css':样式模块,
            'data-source':来源,
            '被点击时':按下,
        },文字,样式={'top':str(顶)+'px','height':str(高)+'px'})


class 日程视图:
    '报告时间轴的界面构造'
    @staticmethod
    def 生成(报告表:list,锚点:int,缩放:object,层级:object,打开:可调用,现在:int)->object:
        '层级为 all 时列等宽。没有报告就给空状态'
        if len(报告表)==0:
            return div({'class':'timeline-empty','data-dsh-css':样式模块},'此时间范围内没有报告')
        每小时=48 if 缩放 is None else 缩放
        刻度=时间刻度(锚点,每小时)
        层集=[]
        for 报告 in 报告表:
            if 报告.层级 not in 层集:
                层集.append(报告.层级)
        层集.sort()
        if 层级 is None and len(层集)>0:
            焦点=层集[0]
        else:
            焦点=层级
        列数=max(1,len(层集))
        列模板='repeat('+str(列数)+',minmax(0,1fr))'
        高度=str(int(刻度.高度))+'px'
        头子=[]
        for 层 in 层集:
            钮属性={'type':'button','data-level':str(层)}
            周期=None
            for 报告 in 报告表:
                if 报告.层级==层:
                    周期=周期工具.已存周期(报告)
                    break
            文字='层级'+' '+str(层)
            if 周期 is not None:
                文字+=' · '+周期工具.格式化周期(周期)
            if 焦点=='all' or 焦点==层:
                钮属性['aria-pressed']='true'
            头子.append(button(钮属性,文字))
        列们=[]
        for 层 in 层集:
            列属性={'class':'timeline-column','data-dsh-css':样式模块,'data-level':str(层)}
            if 焦点==层 or 焦点=='all':
                列属性['data-focused']='true'
            块们=[]
            for 报告 in 报告表:
                if 报告.层级!=层:
                    continue
                顶=刻度.位置(报告.终点)
                底=刻度.位置(报告.起点)
                高=max(8,底-顶)
                首句=''
                if len(报告.摘要.进展)>0:
                    首句=报告.摘要.进展[0]
                文字=首句 if 首句!='' else '报告'

                def 点击_报告块(_事件:object=None,标识:str=报告.标识):
                    '打开这份报告'
                    打开(标识)

                块们.append(报告块(文字,报告.来源,点击_报告块,顶,高))
            列们.append(div(列属性,*块们))
        return div({'class':'timeline-viewport'},
            div({'class':'timeline-scroll-hint timeline-muted','data-dsh-css':样式模块},'竖轴是时间，越往下越早 · 滚动查看更早的报告 · 按住 Ctrl 滚动可缩放'),
            div({'class':'timeline-column-headers','data-dsh-css':样式模块},*头子,样式={'grid-template-columns':列模板}),
            div({'class':'timeline-canvas','data-dsh-css':样式模块},
                div({'class':'timeline-columns','data-dsh-css':样式模块},*列们,样式={
                    'grid-template-columns':列模板,
                    'height':高度,
                }),
                div({'class':'timeline-now','data-dsh-css':样式模块},'现在',样式={
                    'top':str(刻度.位置(现在))+'px',
                }),
                样式={'height':高度},),)
