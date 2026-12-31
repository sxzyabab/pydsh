'侧栏赠金卡片。位置由 CSS 锚点钉在账号按钮上方'
from __future__ import annotations
lazy import time
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import aside,button,div,p,span,元素
lazy from ..ui_基础界面组件 import path,svg
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 组件
lazy from .登记环境 import 账号变了
lazy from .赠金须知 import 赠金到期工具
lazy from .样式_账号须知 import 样式模块,所有样式

__all__=['账号须知卡片','账号须知规格','账号须知规格工具','锚名','所有样式']

锚名='--dsh-account-trigger'#账号按钮上的锚点名，卡片按它定位

铃铛='M3.6355 6.93969C3.6355 4.8398 5.33779 3.1375 7.43768 3.1375C9.53757 3.1375 11.23987 4.8398 11.23987 6.93968V11.363H3.6355V6.93969Z'
铃铛线='M1.641 11.3645H12.36M5.053 13.3095H8.9479M7.4375 4.27422V2.70137912'


@数据类(frozen=True)
class 账号须知规格:
    '''赠金卡片这一轮的只读形状。
    notice 缺席或不是 dict 时单号、正文与到期时间都缺席；
    orderId 缺席按 None，message 缺席或为 None 时是空串；
    expiresAt 缺席时不设到期，永远算还能花；
    onDismiss 缺席或不可调用时不上报。
    '''
    单号:object=None
    须知正文:str=''
    到期于:object=None
    关闭回调:object=None


class 账号须知规格工具:
    '账号须知份额的读取'

    @staticmethod
    def 读账号须知规格(属性:dict)->账号须知规格:
        '外部份额只在这里读一次，渲染只读字段'
        通知=属性['notice'] if 'notice' in 属性 else None
        单号=None
        文=''
        到期于=None
        if type(通知) is dict:
            单号=通知['orderId'] if 'orderId' in 通知 else None
            原始=通知['message'] if 'message' in 通知 else None
            if 原始 is not None:
                文=str(原始)
            到期于=通知['expiresAt'] if 'expiresAt' in 通知 else None
        关闭=属性['onDismiss'] if 'onDismiss' in 属性 else None
        if 关闭 == None or not callable(关闭):
            关闭=None
        return 账号须知规格(
            单号=单号,
            须知正文=文,
            到期于=到期于,
            关闭回调=关闭,
        )


class 账号须知卡片(组件):
    '挂在账号按钮上方。关掉就算看过'
    __样式表__=所有样式
    __监听事件__=(账号变了,)#赠金通知随账号快照换，父级不替它刷

    def 渲染(自身)->元素:
        '铃铛、标题、正文和关闭钮。过期时交一个不占布局的空壳'
        规格=账号须知规格工具.读账号须知规格(自身.属性)
        到期=赠金到期工具.解析到期毫秒(规格.到期于)
        if 到期 is not None and 到期<=int(time.time()*1000):
            return span({'style':'display:contents'})
        return aside({
            'data-dsh-css':样式模块,
            'class':'card',
        },
            div({'data-dsh-css':样式模块,'class':'copy','role':'status'},
                div({'data-dsh-css':样式模块,'class':'title'},
                    span({'data-dsh-css':样式模块,'class':'icon','aria-hidden':'true'},svg({
                        'xmlns':'http://www.w3.org/2000/svg',
                        'width':'14',
                        'height':'14',
                        'viewBox':'0 0 14 14',
                        'fill':'none',
                        'aria-hidden':'true',
                    },
                        path({
                            'd':铃铛,
                            'fill':'currentColor',
                            'fill-opacity':'0.2',
                            'stroke':'currentColor',
                            'stroke-width':'0.875',
                        }),
                        path({
                            'd':铃铛线,
                            'stroke':'currentColor',
                            'stroke-width':'0.875',
                        }),
                    )),
                    span({},'赠金已到账'),
                ),
                p({},规格.须知正文),
            ),
            button({
                'data-dsh-css':样式模块,
                'class':'close',
                'type':'button',
                'aria-label':'关闭',
                '被点击时':自身.点击_关闭按钮,
            },描边图标集.关闭描边({'size':10})),
            样式={
                '定位锚点':锚名,
                '下':'anchor(top)',
                '左':'max(8px, min(anchor(left), calc(100vw - 268px)))',
            },
        )

    def 点击_关闭按钮(自身,_事件:object=None):
        '关掉就算看过'
        规格=账号须知规格工具.读账号须知规格(自身.属性)
        if 规格.关闭回调 is not None:
            规格.关闭回调(规格.单号)
