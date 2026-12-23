'复制会话号的菜单项'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ..ui_基础界面组件 import 材料图标
from ..ui_基础界面组件 import 组件
from .行基础 import 菜单行
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['会话标识菜单项']


@数据类(frozen=True)
class 会话标识菜单项规格:
    '复制会话号菜单项的只读形状'
    会话号:object
    复制:object


def 读会话标识菜单项规格(属性:dict)->会话标识菜单项规格:
    'sessionId 与 copySessionId 必须有'
    if type(属性) is not dict:
        raise TypeError('会话标识份额必须是 dict')
    return 会话标识菜单项规格(
        会话号=属性['sessionId'],
        复制=属性['copySessionId'],
    )


class 会话标识菜单项(组件):
    '菜单最后一项：复制完整会话号'

    def 渲染(自身)->元素:
        '一行菜单项，点击复制'
        规格=读会话标识菜单项规格(自身.属性)

        def 点击_复制(_事件:JavaScript对象|None=None):
            '复制'
            规格.复制(规格.会话号)

        return 菜单行('复制会话 ID',材料图标('content_copy',14),点击_复制)
