'独立的一步轨迹格：序号、种类标签、正文与尾部用量'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span,text
lazy from ...ui_基础界面组件 import 组件
lazy from ..支撑.轨迹记录 import 时长格式#时长标签
lazy from .样式_轨迹格 import 样式模块,所有样式

__all__=['轨迹格','样式模块','所有样式']

种类标签=frozendict({
    'system':'系统',
    'user':'用户',
    'context':'上下文',
    'compacted':'已压缩',
    'message':'消息',
    'tool':'工具',
    'subtool':'子项',
})
标签类=frozendict({
    'system':'tagSystem',
    'user':'tagUser',
    'context':'tagContext',
    'compacted':'tagSystem',
    'message':'tagMessage',
    'tool':'tagTool',
    'subtool':'tagSubtool',
})


class 轨迹格(组件):
    '独立的一步轨迹格。账本行另画，这里留给直接使用'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '序号、种类标签、正文与尾部用量'
        属性=自身.属性
        种类=属性.get('kind') or 'message'
        类名=['root']
        if 属性.get('selected'):
            类名.append('selected')
        if isinstance(属性.get('class'),str) and 属性['class']!='':
            类名.append(属性['class'])
        尾子=[]
        if 种类=='message':
            for 键 in ('input','output','think'):
                值=属性.get(键)
                尾子.append(span({'class':'metric','data-dsh-css':样式模块},
                    text('' if 值 is None else str(值))))
        时间=时长格式.秒(属性.get('timeSeconds'))
        尾子.append(span({'class':'time','data-dsh-css':样式模块},
            text('' if 时间 is None else str(时间))))
        return div({
            'class':' '.join(类名),
            'data-dsh-css':样式模块,
            'data-kind':种类,
            'data-selected':'true' if 属性.get('selected') else None,
        },
            span({'class':'index','data-dsh-css':样式模块},text('#'+str(属性.get('index') or ''))),
            span({'class':'tagSlot','data-dsh-css':样式模块},
                span({'class':'tag '+标签类.get(种类,''),'data-dsh-css':样式模块},text(种类标签.get(种类,种类)))),
            span({'class':'text','data-dsh-css':样式模块},text(属性.get('text') or '')),
            span({'class':'trailing','data-dsh-css':样式模块},*尾子),
        )
