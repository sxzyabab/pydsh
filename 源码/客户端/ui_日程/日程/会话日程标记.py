'侧栏会话行前面的时钟。只在这一会话还有活动任务时出现'
from __future__ import annotations
lazy from pywebbridge.元素 import span,元素
lazy from ...ui_基础界面组件 import 组件
lazy from .会话日程状态 import 用会话日程事实
lazy from ..任务.任务管理图标 import 时钟图标
lazy from ..选择器.目录源 import 目录变了
lazy from ..样式_会话日程标记 import 样式模块,所有样式

__all__=['会话日程标记','样式模块','所有样式']


class 会话日程标记(组件):
    '点标记不激活会话。数量只放在无障碍名字里'
    __样式表__=所有样式
    __监听事件__=(目录变了,)#目录变了就刷新

    def 渲染(自身)->元素:
        '没有活动任务就不画。时钟与数量都在这一棵里'
        属性=自身.属性
        事实=用会话日程事实(属性['目录源'].读快照(),属性['sessionId'])
        if not 事实.有活动():
            return span({'style':'display:contents'})
        return span({
            'class':'mark',
            'data-dsh-css':样式模块,
            'data-session-schedule-mark':'',
            '被点击时':自身.挡住,
        },
            时钟图标(14),
            span({
                'class':'visuallyHidden',
                'data-dsh-css':样式模块,
            },str(事实.数量())+' 个自动化任务'),
        )

    def 挡住(自身,事件:object|None=None):
        '不把点击冒到会话行'
        if 事件 is not None:
            事件.stopPropagation()
