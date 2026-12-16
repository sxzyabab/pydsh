'离开插件页之后仍显示刷新失败'
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import span
from ..ui_基础界面组件 import 图标警告16
from ..ui_基础界面组件 import 吐司
from ..ui_基础界面组件 import 组件
from .呈现 import 提示说明
from .装载存储 import 变化事件

__all__=['插件刷新浮动提示']


@数据类(frozen=True)
class 浮动提示规格:
    '刷新提示这一轮要读的东西。渲染只读这里'
    控制器:object
    关掉提示:可调用


def 读浮动提示规格(属性):
    '只收控制器和关掉提示。页面和 window 不进来，缺了就抛'
    if type(属性) is not dict:
        raise TypeError('插件刷新浮动提示份额必须是 dict')
    for 键 in ('控制器','dismissNotice'):
        if 键 not in 属性:
            raise ValueError('插件刷新浮动提示份额缺少 '+键)
    return 浮动提示规格(
        控制器=属性['控制器'],
        关掉提示=属性['dismissNotice'],
    )


class 插件刷新浮动提示(组件):
    '同一条失败只留一个吐司'
    __监听事件__=(变化事件,)

    def __init__(自身,属性):
        '记下这一轮的规格'
        super().__init__(属性)
        自身.规格=读浮动提示规格(自身.属性)

    def 序号(自身):
        '当前失败提示的序号。不是刷新失败时没有'
        提示=自身.规格.控制器.读快照().提示
        if 提示 is None or 提示['kind']!='refresh-failed':
            return None
        return 提示.get('seq')

    def 子组件(自身):
        '只有刷新失败才留一条吐司。标识带序号，同一条不会重播'
        序号=自身.序号()
        if 序号 is None:
            return ()
        提示=自身.规格.控制器.读快照().提示
        return (('吐司'+str(序号),吐司,{
            'text':提示说明(提示),
            'icon':图标警告16({'size':16}),
            'onDone':自身.规格.关掉提示,
        }),)

    def 渲染(自身):
        '吐司的坑直接就是根；没有失败时交一个不占布局的空壳'
        序号=自身.序号()
        if 序号 is None:
            return span({'style':'display:contents'})
        return 自身.取坑('吐司'+str(序号))
