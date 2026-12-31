'离开插件页之后仍显示刷新失败'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import span,元素
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 组件
lazy from .装载存储 import 变化事件,刷新失败提示
if 仅类型检查:
    from pywebbridge import JavaScript对象

__all__=['插件刷新浮动提示','浮动提示规格']


@数据类(frozen=True)
class 浮动提示规格:
    '刷新提示这一轮要读的东西。渲染只读这里'
    控制器:object
    关掉提示:可调用

    @classmethod
    def 从份额(类,属性:dict)->浮动提示规格:
        '只收控制器和关掉提示。页面和 window 不进来，缺了就抛'
        if type(属性) is not dict:
            raise TypeError('插件刷新浮动提示份额必须是 dict')
        for 键 in ('控制器','dismissNotice'):
            if 键 not in 属性:
                raise ValueError('插件刷新浮动提示份额缺少 '+键)
        return 类(
            控制器=属性['控制器'],
            关掉提示=属性['dismissNotice'],
        )


class 插件刷新浮动提示(组件):
    '同一条失败只留一个吐司'
    __监听事件__=(变化事件,)

    def __init__(自身,属性:dict):
        '记下这一轮的规格'
        super().__init__(属性)
        自身.规格=浮动提示规格.从份额(自身.属性)

    def 刷新提示(自身)->刷新失败提示|None:
        '当前的刷新失败提示。不是刷新失败时没有'
        提示=自身.规格.控制器.读快照().提示
        if not isinstance(提示,刷新失败提示):
            return None
        return 提示

    def 子组件(自身)->tuple:
        '只有刷新失败才留一条吐司。标识带序号，同一条不会重播'
        提示=自身.刷新提示()
        if 提示 is None:
            return ()
        return (('吐司'+str(提示.序号),吐司,{
            'text':提示.说明(),
            'icon':具名图标.警告16({'size':16}),
            'onDone':自身.规格.关掉提示,
        }),)

    def 渲染(自身)->元素|JavaScript对象|None:
        '吐司的坑直接就是根；没有失败时交一个不占布局的空壳'
        提示=自身.刷新提示()
        if 提示 is None:
            return span({'style':'display:contents'})
        return 自身.取坑('吐司'+str(提示.序号))
