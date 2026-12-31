'文档预览里的文件关联，接到共用分体按钮。'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .打开路径 import 桌面变了
lazy from .文件应用 import 关联租约
lazy from .打开目标按钮 import 打开目标规格,打开目标控件,打开操作

__all__=['文件必需份额','打开路径动作']

文件必需份额=('absolutePath','路径控制器','loadDesktop','applications','openPath')


class 打开路径动作(打开目标控件):
    '''查出文件的系统关联再画分体按钮。桌面不可用时不画。

    关联按查询函数与路径共享，最后一个使用者离开时释放；
    空态上主钮更大，显眼标记由子类给。'''
    必需份额=文件必需份额
    __监听事件__=(桌面变了,)#桌面可用性变了就刷新
    显眼=False

    def __init__(自身,属性:dict):
        '记下份额，租约与它的键跨轮复用'
        super().__init__(属性)
        自身.租约=None
        自身.租约键=None

    def 桌面可用(自身)->object:
        '没读过就先问一次'
        可用=自身.属性['路径控制器'].读桌面()
        if 可用 is None:
            自身.属性['loadDesktop']()
            可用=自身.属性['路径控制器'].读桌面()
        return 可用

    def 要画(自身,规格:打开目标规格)->bool:
        '桌面不可用时不画'
        return 自身.桌面可用() is True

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

    def 读规格(自身)->打开目标规格:
        '桌面可用性、关联结果与打开方式读成一份规格'
        路径=自身.属性['absolutePath']
        if 自身.桌面可用() is not True:
            自身.退租约()
            return 打开目标规格(种类='file',路径=路径)
        自身.换租约(路径,自身.属性['applications'])
        关联=自身.租约.快照()
        默认标识=None
        for 应用 in 关联.应用列:
            if 应用.默认:
                默认标识=应用.标识
                break
        打开路径=自身.属性['openPath']

        def 执行(操作:打开操作)->str|None:
            '揭示，或用点名的应用打开'
            动作='reveal' if 操作.种类=='reveal' else 'open'
            应用标识=操作.标识 if 操作.种类=='application' else None
            return 打开路径(路径,动作,应用标识)

        return 打开目标规格(
            种类='file',
            应用列=关联.应用列,
            默认标识=默认标识,
            加载中=关联.加载中,
            失败=关联.失败,
            显眼=自身.显眼,
            路径=路径,
            刷新关联=自身.租约.刷新,
            执行=执行,
        )

    def 拆除(自身):
        '先退关联租约，再走外壳'
        自身.退租约()
        super().拆除()
