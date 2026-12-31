'轨迹组头：标题和可选的次要描述'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span,text
lazy from ...ui_基础界面组件 import 组件
lazy from .样式_轨迹组头 import 样式模块,所有样式

__all__=['轨迹组头','样式模块','所有样式']


class 轨迹组头(组件):
    '标题和可选的次要描述'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '标题始终在。描述空了就不画'
        属性=自身.属性
        子=[span({'class':'title','data-dsh-css':样式模块},text(属性.get('title') or ''))]
        描述=属性.get('description')
        if isinstance(描述,str) and 描述!='':
            子.append(span({'class':'description','data-dsh-css':样式模块},text(描述)))
        return div({'class':'root','data-dsh-css':样式模块},*子)
