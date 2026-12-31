'分叉会话的菜单项。当前会话不允许 session/fork 时不画'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ..ui_基础界面组件 import 材料图标
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_通用设置 import 快捷键变了
lazy from .行基础 import 行基础工具
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['分叉会话菜单项']


@数据类(frozen=True)
class 分叉菜单项规格:
    '分叉菜单项的只读形状'
    会话号:object
    快捷:object
    分叉:object


class 分叉会话菜单项(组件):
    '在最后一轮已完成处分叉'
    __监听事件__=(快捷键变了,)

    def 规格(自身)->分叉菜单项规格:
        '这一轮的规格'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('分叉菜单项份额必须是 dict')
        快捷=属性.get('快捷键')
        if 快捷 is None:
            快捷行=None
        else:
            快捷行=None
            for 行 in 快捷.读目录() or []:
                if 行['id']=='session.fork':
                    快捷行=行
                    break
        return 分叉菜单项规格(
            会话号=属性['sessionId'],
            快捷=快捷行,
            分叉=属性['forkSession'],
        )

    def 渲染(自身)->元素:
        '一行菜单项'
        规格=自身.规格()

        def 点击_分叉(_事件:JavaScript对象|None=None):
            '分叉'
            规格.分叉(规格.会话号)

        return 行基础工具.菜单行('分叉会话',材料图标('call_split',14),点击_分叉)
