'轨迹轮次头：轮次号与四列说明'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span,text
lazy from ...ui_基础界面组件 import 组件
lazy from .样式_轨迹轮次头 import 样式模块,所有样式

__all__=['轨迹轮次头','样式模块','所有样式']


class 轨迹轮次头(组件):
    '粘性轮次条：第 N 轮，以及输入、输出、思考、时间'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '标题与四列'
        文='第 '+str(自身.属性.get('turn') or 1)+' 轮'
        列子=[]
        for 列名 in ('输入','输出','思考','时间'):
            列子.append(span({'class':'column','data-dsh-css':样式模块},列名))
        return div({'class':'root','data-dsh-css':样式模块},
            div({'class':'inner','data-dsh-css':样式模块},
                span({'class':'title','data-dsh-css':样式模块},text(文)),
                div({'class':'columns','data-dsh-css':样式模块,'aria-hidden':'true'},*列子),
            ))
