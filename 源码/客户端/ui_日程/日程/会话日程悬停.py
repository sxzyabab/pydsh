'悬停卡里最多两条活动任务。时间在挂上时取一次，指针停着不走'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span,time,元素
lazy from ...ui_基础界面组件 import 组件
lazy from .会话日程状态 import 用会话日程事实
lazy from .日程格式 import 日程记录,日程格式工具
lazy from ..任务.任务管理图标 import 时钟图标
lazy from ..选择器.相对时钟 import 现在毫秒
lazy from ..选择器.目录源 import 目录变了
lazy from ..样式_会话日程标记 import 样式模块,所有样式

__all__=['会话日程悬停','悬停任务上限','样式模块','所有样式']

悬停任务上限=2


class 会话日程悬停(组件):
    '逾期在前。超出两条写另有多少个'
    __样式表__=所有样式
    __监听事件__=(目录变了,)#目录变了就刷新，时间仍是挂上时那一次

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存挂上时刻'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.现在=None

    def 渲染(自身)->元素:
        '两条任务与省略计数。没有活动任务时什么都不画，但根仍在'
        属性=自身.属性
        if 自身.现在 is None:
            自身.现在=现在毫秒()
        事实=用会话日程事实(属性['目录源'].读快照(),属性['sessionId'])
        根属性={
            'class':'tasks',
            'data-dsh-css':样式模块,
            'data-session-schedule-tasks':'',
        }
        if not 事实.有活动():
            return div(根属性)
        #按逾期排序后最多取两条，其余收成一句省略
        有序=日程记录.排序(事实.记录表,自身.现在)
        显示=有序[:悬停任务上限]
        省略=len(有序)-len(显示)
        行列表=[]
        for 记录 in 显示:
            两段=日程格式工具.下次运行两段(记录.计划于,自身.现在)
            行列表.append(div({
                'class':'task',
                'data-dsh-css':样式模块,
                'data-session-schedule-task':'',
            },
                span({
                    'class':'taskIcon',
                    'data-dsh-css':样式模块,
                    'aria-hidden':'true',
                },时钟图标(12)),
                span({
                    'class':'taskBody',
                    'data-dsh-css':样式模块,
                },
                    span({'class':'taskName','data-dsh-css':样式模块},记录.标题),
                    span({'class':'taskTiming','data-dsh-css':样式模块},
                        记录.频率文本(提醒目录=True)+' · ',
                        time({'dateTime':记录.计划于},两段.绝对),
                        ' ',
                        span({'class':'taskRelative','data-dsh-css':样式模块},两段.相对),
                    ),
                ),
            ))
        if 省略>0:
            行列表.append(div({
                'class':'omitted',
                'data-dsh-css':样式模块,
            },'另有 '+str(省略)+' 个任务'))
        return div(根属性,*行列表)
