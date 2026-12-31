'timeline_tasks 的对话卡片。点任务打开侧栏里的那一条'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,li,span,strong,ul
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..外观.ui_图标 import 时间线图标
lazy from ..外观.ui_进度 import 进度视图
lazy from ..样式_时间线 import 样式模块,所有样式

__all__=['任务卡']


class 任务项(li):
    '卡片里的一条任务。点它打开侧栏里的那一条'
    def __init__(自身,文字:str,状态:str,按下:可调用):
        '状态写在按钮上'
        super().__init__({},button({
            'type':'button',
            'class':'timeline-card-task',
            'data-dsh-css':样式模块,
            'data-status':状态,
            '被点击时':按下,
        },文字))


class 任务卡(组件):
    '工具结果上的进度卡片'
    __样式表__=所有样式

    @staticmethod
    def 读取回执(属性:dict)->dict|None:
        '工具调用块里持久化的呈现元数据'
        块=属性.get('block')
        元=None if not isinstance(块,dict) else 块.get('meta')
        if isinstance(元,dict) and isinstance(元.get('timeline'),dict):
            return 元['timeline']
        return None

    def 渲染(自身)->object:
        '整张卡片。回执缺了就只写未确认那一句'
        根属性={'class':'timeline-tool-update','data-dsh-css':样式模块}
        回执=任务卡.读取回执(自身.属性)
        if not isinstance(回执,dict):
            return div(根属性,
                div({'class':'timeline-card-failure','data-dsh-css':样式模块},'任务更新未确认'))
        卡属性={'class':'timeline-task-card','data-dsh-css':样式模块}
        if 回执['after']>回执['before']:
            卡属性['data-increased']='true'
        项列=[]
        for 任务 in 回执['tasks']:
            def 点击_任务项(_事件:object=None,任务标识:str=任务['id'],树标识:str=回执['tree']):
                '交给侧栏打开这条任务'
                打开=自身.属性.get('openTask')
                if callable(打开):
                    打开(树标识,任务标识)

            项列.append(任务项(任务['title'],任务['status'],点击_任务项))
        卡子=[
            div({'class':'timeline-card-heading','data-dsh-css':样式模块},
                strong({},时间线图标(14),span({},回执['title'])),
                div({'class':'timeline-card-progress','data-dsh-css':样式模块},
                    strong({},进度视图.百分比文本(回执['before'],2)),
                    strong({},进度视图.百分比文本(回执['after'],2)),),),
            ul({'class':'timeline-card-tasks','data-dsh-css':样式模块},*项列),
        ]
        if 回执['total']>len(回执['tasks']):
            卡子.append(div({'class':'timeline-card-more','data-dsh-css':样式模块},
                f'打开任务树 · 另有 {回执["total"]-len(回执["tasks"])} 项更新'))
        return div(根属性,div(卡属性,*卡子))
