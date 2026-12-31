'暂停、继续和优先级。点下去交给请求器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,option,select
lazy from ..样式_时间线 import 样式模块

__all__=['任务动作视图']

优先级选项=(None,'P0','P1','P2','P3')


class 动作按钮(button):
    '暂停或继续的一颗控制按钮'
    def __init__(自身,文字:str,动作:str,发送:可调用,意图:str):
        '点下去只把意图交给外面'
        def 点击_动作按钮(_事件:object=None):
            '把意图交给外面'
            发送(意图)

        super().__init__({
            'type':'button','class':'timeline-task-action','data-dsh-css':样式模块,
            'data-action':动作,'被点击时':点击_动作按钮,
        },文字)


class 任务动作视图:
    '暂停、继续与优先级控件界面构造'
    @staticmethod
    def 生成(当前优先级:str|None,发送:可调用,改优先级:可调用)->object:
        '三个控件：暂停、继续、优先级'
        项列=[]
        for 值 in 优先级选项:
            if 值 is None:
                项属性={'value':''}
                文字='无'
            else:
                项属性={'value':值}
                文字=值+' '+{'P0':'紧急','P1':'高','P2':'中','P3':'低'}[值]
            if 当前优先级==值:
                项属性['selected']=True
            项列.append(option(项属性,文字))

        def 改了(事件:object=None):
            '空字符串是清除优先级'
            目标=getattr(事件,'target',None)
            if 目标 is None:
                return
            值=getattr(目标,'value','') or ''
            改优先级(None if 值=='' else 值)

        return div({'class':'timeline-task-controls','data-dsh-css':样式模块},
            div({'class':'timeline-task-grid','data-dsh-css':样式模块},
                动作按钮('请求暂停','pause',发送,'pause'),
                动作按钮('请求继续','resume',发送,'resume'),
                select({
                    'class':'timeline-priority-menu','aria-label':'优先级',
                    '已变更时':改了,
                },*项列),),
            div({'class':'timeline-muted','data-dsh-css':样式模块},'会在对话里发一条请求，智能体做完手头这一步后处理。要马上停下，请用输入框上的停止按钮'),)
