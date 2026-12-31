'外观偏好：标题和浅色、深色、跟随系统三个方块'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_外观行 import 样式模块,所有样式

__all__=['外观行','所有样式','外观偏好变了']

外观偏好变了='ui-theme/appearance-changed'#由 装配.外观存储 同步后广播

立方=(
    ('light','浅色',具名图标.浅色16),
    ('dark','深色',具名图标.深色16),
    ('system','跟随系统',具名图标.跟随系统16),
)


class 外观行(组件):
    '外观偏好：标题和浅色、深色、跟随系统三个方块'
    __样式表__=所有样式
    必需份额=('外观','setTheme')
    __监听事件__=(外观偏好变了,)

    def 渲染(自身)->object:
        '标题与三颗方块'
        偏好=自身.属性['外观'].读快照().偏好#持久偏好，不看已经解析的活动主题
        钮列表=[]
        for 标识,标签,画立方 in 立方:
            选中=偏好==标识
            钮列表.append(button({
                'type':'button',
                'class':'themeCube selected' if 选中 else 'themeCube',
                'data-dsh-css':样式模块,
                'aria-pressed':'true' if 选中 else 'false',
                '被点击时':自身.绑外观项(标识),
            },画立方({}),标签))
        return div({'class':'group','data-dsh-css':样式模块},
            div({'class':'title','data-dsh-css':样式模块},'外观'),
            div({'class':'cubeRow','data-dsh-css':样式模块},*钮列表),
        )

    def 绑外观项(自身,标识:str)->可调用:
        '每一颗方块配一个只认自己偏好的回调'
        def 点击_外观项(_事件:object=None):
            '写入该偏好'
            自身.属性['setTheme'](标识)
        return 点击_外观项
