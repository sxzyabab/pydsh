'分叉会话的菜单项。当前会话不允许 session/fork 时不画'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ..ui_基础界面组件 import 材料图标
from ..ui_基础界面组件 import 组件
from ..ui_通用设置 import 快捷键变了
from .行基础 import 菜单行
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['分叉会话菜单项']


def 找分叉快捷(行列:list|None)->dict|None:
    '分叉命令的快捷键。没有就是 None'
    for 行 in 行列 or []:
        if 行['id']=='session.fork':
            return 行
    return None


@数据类(frozen=True)
class 分叉菜单项规格:
    '分叉菜单项的只读形状'
    会话号:object
    快捷:object
    分叉:object


def 读分叉菜单项规格(属性:dict)->分叉菜单项规格:
    'sessionId 与 forkSession 必须有，快捷键服务缺席时没有键位提示'
    if type(属性) is not dict:
        raise TypeError('分叉菜单项份额必须是 dict')
    快捷=属性.get('快捷键')
    return 分叉菜单项规格(
        会话号=属性['sessionId'],
        快捷=None if 快捷 is None else 找分叉快捷(快捷.读目录()),
        分叉=属性['forkSession'],
    )


class 分叉会话菜单项(组件):
    '在最后一轮已完成处分叉'
    __监听事件__=(快捷键变了,)

    def 规格(自身)->分叉菜单项规格:
        '这一轮的规格'
        return 读分叉菜单项规格(自身.属性)

    def 渲染(自身)->元素:
        '一行菜单项'
        规格=自身.规格()

        def 点击_分叉(_事件:JavaScript对象|None=None):
            '分叉'
            规格.分叉(规格.会话号)

        return 菜单行('分叉会话',材料图标('call_split',14),点击_分叉)
