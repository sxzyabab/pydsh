'全应用一条删除结果横幅。pending 不弹'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,元素
lazy from ...ui_基础界面组件 import 吐司
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 具名图标

__all__=['删除提示','横幅状态','横幅通知','提示变了']

提示变了='schedule/toast-changed'#应用 发布提示 广播


@数据类(frozen=True)
class 横幅通知:
    '一条横幅：种类与序号。序号让同一种横幅连发时也换新的一条'
    种类:str
    序号:int


class 横幅状态:
    '本插件唯一的横幅状态。换一条就记下新序号，由应用广播'
    def __init__(自身):
        '一开始没有横幅'
        自身.当前=None
        自身.序号=0

    def 记(自身,种类:str)->横幅通知:
        '换一条横幅并交出它'
        自身.序号=自身.序号+1
        自身.当前=横幅通知(种类=种类,序号=自身.序号)
        return 自身.当前

    def 关掉(自身):
        '横幅自己倒计时结束'
        自身.当前=None


class 删除提示(组件):
    '删成了用成功横幅，没确认用警告。没有通知就留一个空壳'
    __样式表__=()
    __监听事件__=(提示变了,)#横幅换了就刷新

    def 读种类(自身)->str|None:
        '当前横幅种类。没有通知就是 None'
        通知=自身.属性['提示'].当前
        if 通知 is None:
            return None
        return 通知.种类

    def 子组件(自身)->tuple:
        '有通知才有那一条吐司。标识带种类，换一种就是新的一条，同一种不重开计时'
        种类=自身.读种类()
        if 种类 is None:
            return ()
        关掉=自身.属性.get('dismiss')
        if 种类=='deleted':
            份额={'text':'任务已删除','tone':'success','onDone':关掉}
        else:
            份额={'text':'无法删除任务','icon':具名图标.警告16({}),'onDone':关掉}
        return (('条-'+种类,吐司,份额),)

    def 渲染(自身)->元素:
        '外壳不占布局。吐司的坑放在这里，由渲染器安放'
        种类=自身.读种类()
        坑=自身.取坑('条-'+种类) if 种类 is not None else None
        if 坑 is None:
            return div({'style':'display:contents'})
        return div({'style':'display:contents'},坑)
