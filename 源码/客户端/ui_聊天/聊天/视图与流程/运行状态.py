'运行状态。回合还在跑时，流末尾的深度求索与用时'
from __future__ import annotations
lazy import time as 时间模块
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span,text
lazy from .....工具.线程调度 import 线程调度器#实况用时每秒一拍
lazy from ....ui_基础界面组件 import path,svg
lazy from ....ui_基础界面组件 import 闪烁文字
lazy from ....ui_基础界面组件 import 组件
lazy from ..卡片.消息铬 import 实况时钟间隔毫秒,消息时钟
lazy from ..样式_聊天视图 import 样式模块,所有样式 as 运行样式
lazy from ..样式_无障碍 import 样式模块 as 无障碍模块,所有样式 as 无障碍样式
lazy from ....ui_基础界面组件 import 文字闪烁所有样式 as 闪烁样式

__all__=['运行状态','所有样式']

所有样式=[*运行样式,*无障碍样式,*闪烁样式]

静止路径=(
    'M8.844 13.742C8.967 12.328 8.45 10.4 8.45 9.65C8.45 8.94 '
    '8.88 8.43 9.6 8.43C11.285 8.43 12.106 8.281 12.685 8.104'
    'C13.71 7.791 14.585 6.768 15.055 5.945C15.137 5.803 '
    '14.99 5.641 14.829 5.671C13.829 5.86 12.828 5.376 '
    '11.827 4.978C10.659 4.514 9.491 4.707 8.935 4.876'
    'C8.805 4.915 8.658 4.819 8.636 4.686C8.468 3.643 '
    '7.405 2.615 5.498 2.238C4.54 2.048 3.748 1.574 '
    '3.347 1.202C3.252 1.113 3.088 1.125 3.03 1.242'
    'C2.628 2.059 2.168 3.82 5.248 6.115C5.82 6.494 '
    '6.31 6.785 6.574 7.637C6.72 8.104 6.157 9.168 '
    '6.061 9.368C5.157 11.27 5.089 12.19 4.926 13.742'
)


@数据类(frozen=True)
class 运行状态规格:
    'startTime 缺席、为 None 或非数字时不显示用时，也不排时钟'
    起点:object=None
    有起点:bool=False


class 运行状态规格读取:
    '运行状态份额的归一'
    @staticmethod
    def 读运行状态规格(属性:dict)->运行状态规格:
        '份额只在这里读一次，渲染只读字段'
        原起点=属性.get('startTime')
        if type(原起点) not in (int,float) or type(原起点) is bool:
            return 运行状态规格()
        return 运行状态规格(起点=原起点,有起点=True)


class 运行状态(组件):
    '回合还在跑时，流末尾的深度求索。有起点就按秒刷新用时'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，计时留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.现在=int(时间模块.time()*1000)
        自身.定时=None

    def 渲染(自身)->object:
        '无障碍状态、分隔线、鲸图标与闪烁文字。有起点时先按当前时点重算用时'
        规格=读运行状态规格(自身.属性)
        #这一轮渲染顺手排钟或撤钟，标签用刚取到的现在
        自身.排钟(规格)
        文=自身.标签(规格)
        鲸=svg({
            'class':'runningWhaleStill',
            'data-dsh-css':样式模块,
            'width':'100%',
            'height':'100%',
            'viewBox':'0 0 16 16',
            'fill':'none',
        },path({
            'd':静止路径,
            'stroke':'currentColor',
            'stroke-width':'1',
        }))
        return div({
            'class':'running',
            'data-dsh-css':样式模块,
            'data-chat-running':'',
        },
            span({
                'class':'visuallyHidden',
                'data-dsh-css':无障碍模块,
                'role':'status',
                'aria-live':'polite',
                'aria-atomic':'true',
            },text('深度求索中')),
            span({
                'class':'runningDivider',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            }),
            span({'class':'runningContent','data-dsh-css':样式模块},
                span({
                    'class':'runningIcon',
                    'data-dsh-css':样式模块,
                    'aria-hidden':'true',
                },
                    span({
                        'class':'runningWhaleAnimated',
                        'data-dsh-css':样式模块,
                    }),
                    鲸),
                闪烁文字(文,True,'runningText')))

    def 标签(自身,规格:运行状态规格)->str:
        '有起点就带上用时'
        if not 规格.有起点:
            return '深度求索中'
        经过=max(1000,自身.现在-规格.起点)
        时长=''.join(段.文本 for 段 in 消息时钟.格式化运行时长(经过))
        return f'深度求索中，用时 {时长} ···'

    def 排钟(自身,规格:运行状态规格):
        '有起点才每秒走一次'
        自身.现在=int(时间模块.time()*1000)
        if 自身.定时 is not None and not 规格.有起点:
            自身.定时()
            自身.定时=None
        if 自身.定时 is None and 规格.有起点:
            自身.定时=线程调度器.排间隔(实况时钟间隔毫秒,自身.走)

    def 走(自身):
        '每秒刷新用时'
        自身.刷新()

    def 拆除(自身):
        '撤掉计时'
        定时=自身.定时
        自身.定时=None
        if 定时 is not None:
            定时()
        super().拆除()
