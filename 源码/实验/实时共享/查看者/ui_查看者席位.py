'查看页陈述一项事实。readOnly 时是标签，否则是同一份描述上的按钮'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import span
lazy from .样式_查看者席位 import 样式模块

__all__=['查看者席位优先级','席位描述']

查看者席位优先级=-10


def 席位描述(种类:object,数值:object,标题:object,说明:object,只读:object,选择:可调用|None=None)->object:
    '一颗席位。可点性与种类写在根上，回调由调用方给'
    属性={
        'class':'seat','role':'button','data-dsh-css':样式模块,
        'title':'' if 标题 is None else str(标题),
        'data-liveshare-viewer-seat':种类 or '',
    }
    if 只读 is True:
        属性['aria-disabled']='true'
    else:
        属性['tabIndex']='0'
        if callable(选择):
            属性['被点击时']=选择
    return span(属性,
        span({'data-dsh-css':样式模块,'class':'value'},'' if 数值 is None else str(数值)),
        span({'data-dsh-css':样式模块,'class':'note'},'' if 说明 is None else str(说明)),
    )
