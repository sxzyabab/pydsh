'''桌面平台页的标题栏与返回钮。
上游把远程内容和凭证放进 Electron 主进程开的原生子视图，按视口矩形 open、
resize 时 setBounds、关闭时 close，这些都在 preload 的 dshPlatform 桥上。
本树没有 Electron 主进程与这个预加载桥，也没有窗口尺寸同步、失败重开、
背景 inert 与焦点回收，所以视口是空的，只画出标题栏和返回钮。'''
from __future__ import annotations
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import button,div,header,span
from ..ui_基础界面组件 import 具名图标
from .样式_平台覆盖层 import 样式模块,所有样式

__all__=['平台覆盖层','平台覆盖层规格','读平台覆盖层规格','所有样式']


@数据类(frozen=True)
class 平台覆盖层规格:
    '''平台页这一轮的只读形状。
    backLabel 缺席、None 或空串时是「返回 DeepSeek Harness」；
    onClose 缺席或不可调用时返回钮什么都不做。
    '''
    返回文:str='返回 DeepSeek Harness'
    关闭:object=None


def 读平台覆盖层规格(属性:dict)->平台覆盖层规格:
    '外部份额只在这里读一次，渲染只读字段'
    返回文=属性['backLabel'] if 'backLabel' in 属性 else None
    if 返回文 == None or 返回文=='':
        返回文='返回 DeepSeek Harness'
    关闭=属性['onClose'] if 'onClose' in 属性 else None
    if 关闭 == None or not callable(关闭):
        关闭=None
    return 平台覆盖层规格(返回文=返回文,关闭=关闭)


class 平台覆盖层(div):
    '整窗的平台容器：标题栏、返回钮与空视口。没有原生桥，视口里没有内容'

    def __init__(自身,属性:dict):
        规格=读平台覆盖层规格(属性)

        def 点击_返回按钮(_事件:object=None):
            '回到 Harness'
            if 规格.关闭 != None:
                规格.关闭()
        返回=button({
            'data-dsh-css':样式模块,
            'class':'back',
            '被点击时':点击_返回按钮,
        },
            具名图标.左chevron14({'size':16}),
            规格.返回文,
        )
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'overlay',
            'role':'dialog',
            'aria-modal':'true',
            'aria-label':规格.返回文,
        },
            header({
                'data-dsh-css':样式模块,
                'class':'header',
                'data-window-drag':'',
            },
                div({'data-dsh-css':样式模块,'class':'controls'},
                    span({
                        'data-dsh-css':样式模块,
                        'class':'trafficLights',
                        'aria-hidden':'true',
                    }),
                    返回,
                ),
            ),
            div({'data-dsh-css':样式模块,'class':'viewport'}),
        )
