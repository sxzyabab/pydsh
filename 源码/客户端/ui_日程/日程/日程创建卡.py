'回合里一张 schedule_create 卡片'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,pre,span,元素
lazy from ...ui_基础界面组件 import 按钮
lazy from ...ui_基础界面组件 import 组件
lazy from .日程创建模型 import 日程创建卡模型
lazy from .日程格式 import 日程记录
lazy from ..任务.任务管理图标 import 时钟图标
lazy from ..选择器.目录源 import 目录变了
lazy from ..样式_日程创建卡 import 样式模块,所有样式

__all__=['日程创建卡','样式模块','所有样式']


class 日程创建卡(组件):
    '能打开的卡有整行热区和打开按钮。读不出任务就只留标题和原文'
    __样式表__=所有样式
    __监听事件__=(目录变了,)#父级只换份额不刷子级，这一张靠自己的监听按新份额重铺

    def 渲染(自身)->元素:
        '按这次的块画出可开热区、行与回退原文'
        #还没有目录记录，或记录已空，就用模型上的任务和标题
        属性=自身.属性
        模型=日程创建卡模型.读(属性.get('block') or {},属性.get('toolName') or '')
        有当前='currentTask' in 属性
        当前=属性.get('currentTask')
        已删=有当前 and 当前 is None
        if (not 有当前) or 当前 is None:
            任务=模型.任务
            标题=模型.标题
        else:
            任务=当前
            标题=当前.标题
        可开=任务 is not None and not 已删
        #已删写已删除，否则写频率；可开时先垫一层整行热区
        频文=None
        if 任务 is not None or 已删:
            频文='已删除' if 已删 else 任务.频率文本()
        子=[]
        if 可开:
            子.append(button({
                'type':'button',
                'class':'cardOpen',
                'data-dsh-css':样式模块,
                'aria-label':'打开任务详情：'+标题,
                '被点击时':自身.绑打开(属性,任务),
            }))
        体子=[span({'class':'title','data-dsh-css':样式模块},标题)]
        if 频文 is not None:
            体子.append(span({'class':'frequency','data-dsh-css':样式模块},频文))
        行子=[
            span({'class':'leading','data-dsh-css':样式模块},时钟图标(18)),
            span({'class':'body','data-dsh-css':样式模块},*体子),
        ]
        if 可开:
            行子.append(span({'class':'openButton','data-dsh-css':样式模块},按钮(
                子节点='打开',变体='outline',尺寸='sm',按下=自身.绑任务项(属性,任务))))
        子.append(div({'class':'row','data-dsh-css':样式模块},*行子))
        #读不出任务时把模型原文留在卡片下面
        if 任务 is None and 模型.原文 is not None:
            子.append(pre({'class':'fallback','data-dsh-css':样式模块},模型.原文))
        return div({
            'class':'card',
            'data-dsh-css':样式模块,
            'data-tool':'schedule_create',
        },*子)

    def 绑打开(自身,属性:dict,任务:日程记录)->可调用:
        '整行打开详情'
        def 打开(事件:object|None=None):
            属性['openTaskDetail'](任务.标识)
        return 打开

    def 绑任务项(自身,属性:dict,任务:日程记录)->可调用:
        '打开按钮进详情'
        def 点击_任务项(事件:object|None=None):
            属性['openTaskDetail'](任务.标识)
        return 点击_任务项
