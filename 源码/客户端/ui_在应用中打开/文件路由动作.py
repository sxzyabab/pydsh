'投递和变更文件走所属会话的授权地址，再接到共用分体按钮。'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .文件应用 import 关联租约
lazy from .打开目标按钮 import 打开目标规格,打开目标控件,打开操作

__all__=['查询路由','文件路由动作']


def 查询路由(网址:object,信号:object)->object:
    '这个网页引擎不通过浏览器请求宿主。没有应用，回落到显示位置'
    return None


class 文件路由动作(打开目标控件):
    '''不绕开所属会话的授权地址。没有可用性时不画。

    关联按授权网址共享，最后一个使用者离开时释放。'''
    必需份额=('onAction','上下文')

    def __init__(自身,属性:dict):
        '租约与它的键跨轮复用'
        super().__init__(属性)
        自身.租约=None
        自身.租约键=None

    def 换租约(自身,目标:object,查询:可调用):
        '同一目标与查询沿用原租约，换了就退旧的'
        键=(目标,查询)
        if 自身.租约 is not None and 自身.租约键==键:
            return
        自身.退租约()
        自身.租约键=键
        自身.租约=关联租约(目标,查询,自身.刷新,自身.属性['上下文'])

    def 退租约(自身):
        '最后一个使用者离开时退掉共享查询'
        if 自身.租约 is not None:
            自身.租约.拆除()
            自身.租约=None
        自身.租约键=None

    def 取网址(自身)->str|None:
        '这一份的授权地址'
        网址=None
        if 'actionUrl' in 自身.属性 and 自身.属性['actionUrl'] is not None:
            网址=str(自身.属性['actionUrl'])
        return 网址

    def 要画(自身,规格:打开目标规格)->bool:
        '没有可用性时不画'
        启用='available' in 自身.属性 and 自身.属性['available'] is True
        if 启用 is not True:
            自身.退租约()
        return 启用

    def 读规格(自身)->打开目标规格:
        '这一份的关联结果与打开方式读成一份规格'
        网址=自身.取网址()
        规格=打开目标规格(种类='file',路径=网址)
        if 自身.要画(规格) is not True:
            自身.退租约()
            return 规格
        自身.换租约(网址,查询路由)
        关联=自身.租约.快照()
        默认标识=None
        for 应用 in 关联.应用列:
            if 应用.默认:
                默认标识=应用.标识
                break
        动作回调=自身.属性['onAction']

        def 执行(操作:打开操作)->object:
            '打开或显示位置交给所属会话'
            动作='reveal' if 操作.种类=='reveal' else 'open'
            应用标识=操作.标识 if 操作.种类=='application' else None
            return 动作回调(动作,应用标识)

        return 打开目标规格(
            种类='file',
            应用列=关联.应用列,
            默认标识=默认标识,
            加载中=关联.加载中,
            失败=关联.失败,
            是否忙碌='pending' in 自身.属性 and 自身.属性['pending'] is True,
            路径=网址,
            刷新关联=自身.租约.刷新,
            执行=执行,
        )

    def 拆除(自身):
        '先退关联租约，再走外壳'
        自身.退租约()
        super().拆除()
