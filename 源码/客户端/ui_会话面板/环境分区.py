'内建的环境分区：把环境行槽画进分区体'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 组件
lazy from .槽位 import 槽名环境行

__all__=['环境分区']


class 环境分区(组件):
    'conversation.session.panel.section 的 environment 条目'

    def 渲染(自身)->object:
        '''把属主份额交给环境行槽，交回的节点就是分区体。
        没有槽位出口时只交一个不占布局的空壳。
        presentation 与 dismissOverlay 由面板按分区属主份额给出。
        '''
        属性=自身.属性
        if 'renderSlot' not in 属性:
            return div({'style':'display:contents'})
        盒=属性['renderSlot'](槽名环境行,{
            'presentation':属性['presentation'],
            'dismissOverlay':属性['dismissOverlay'],
        })
        return div({'style':'display:contents'},盒)
