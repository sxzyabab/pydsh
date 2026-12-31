'刷新时旋转的图标。检查结束前一直转'
from __future__ import annotations
lazy from ....客户端.ui_基础界面组件 import path,svg
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_刷新标记 import 所有样式,样式模块

__all__=['刷新标记']


class 刷新标记(组件):
    '转的时候带 data-turning'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '一条开口弧线接一支折角箭头'
        表={'data-dsh-css':样式模块,'class':'glyph','aria-hidden':'true'}
        if 自身.属性.get('turning'):
            表['data-turning']=''
        return svg({
            'viewBox':'0 0 16 16','width':'15','height':'15',
            'fill':'none','stroke':'currentColor',
        },
            path({'d':'M13 8a5 5 0 1 1-1.2-3.2'}),
            path({'d':'M13 2.5V5.5H10'}),
        )
