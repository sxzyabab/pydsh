'额度页。已有额度时继续在前，没有额度时充值在前'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,h1,p,元素
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式
lazy from ..ui_基础界面组件 import 组件
lazy from .上手引导状态 import 引导变了
lazy from .上手引导插图 import 上手引导插图,插图地址工具
lazy from .样式_桌面上手引导 import 样式模块,所有样式 as 桌面样式

__all__=['上手引导额度步','额度步规格','额度步规格工具','所有样式']

所有样式=(*桌面样式,*按钮样式)


@数据类(frozen=True)
class 额度步规格:
    '''一步额度选择的只读形状。
    funded 缺席按没有额度；
    canRecharge 缺席按不能充值；
    busy 缺席按 False；
    onContinue、onRecharge、onLater 缺席就不响应。
    '''
    已有额度:bool=False
    能充值:bool=False
    是否忙碌:bool=False
    继续:可调用|None=None
    去充值:可调用|None=None
    稍后:可调用|None=None


class 额度步规格工具:
    '额度步份额的读取'

    @staticmethod
    def 读额度步规格(属性:dict)->额度步规格:
        '外部份额只在这里读一次'
        if type(属性) is not dict:
            raise TypeError('上手引导额度步份额必须是 dict')
        return 额度步规格(
            已有额度=bool(属性.get('funded')),
            能充值=bool(属性.get('canRecharge')),
            是否忙碌=bool(属性.get('busy')),
            继续=属性.get('onContinue'),
            去充值=属性.get('onRecharge'),
            稍后=属性.get('onLater'),
        )


class 上手引导额度步(组件):
    '已有额度时继续在前。没有额度时充值在前'
    __样式表__=所有样式
    __监听事件__=(引导变了,)#父级只换份额，画由这一层自己刷

    def 渲染(自身)->元素:
        '插图、说明和两个按钮'
        规格=额度步规格工具.读额度步规格(自身.属性)
        浅,深='onboarding-recharge-zh.webp','onboarding-recharge-zh-dark.webp'
        图=上手引导插图({
            'src':插图地址工具.图地址(浅),
            'darkSrc':插图地址工具.图地址(深),
            'class':'creditIllustration',
        })
        题=h1({'id':'desktop-onboarding-title','tabIndex':-1},
            '准备可用额度')
        文=div({'data-dsh-css':样式模块,'class':'copy'},
            题,
            p({'data-dsh-css':样式模块,'class':'heroDescription'},
                'DeepSeek Harness 执行任务时，会根据模型与'
                '工具使用的 token 量扣除额度。请提前添加额度，'
                '避免任务在执行过程中被迫中断。你的余额只会在 '
                'Agent 实际执行任务时消耗。'),
            div({'data-dsh-css':样式模块,'class':'creditActions'},
                自身.主按钮(规格),自身.次按钮(规格)),
        )
        return div({'data-dsh-css':样式模块,'class':'content credit'},图,文)

    def 点击_主要按钮(自身,_事件:object=None):
        '已有额度则继续，否则去充值'
        规格=额度步规格工具.读额度步规格(自身.属性)
        if 规格.已有额度:
            回调=规格.继续
        else:
            回调=规格.去充值
        if 回调 is not None:
            回调()

    def 点击_次要按钮(自身,_事件:object=None):
        '已有额度则去充值，否则稍后再说'
        规格=额度步规格工具.读额度步规格(自身.属性)
        if 规格.已有额度:
            回调=规格.去充值
        else:
            回调=规格.稍后
        if 回调 is not None:
            回调()

    def 主按钮(自身,规格:额度步规格)->元素:
        '主按钮的文字与禁用随额度变化'
        文字='继续' if 规格.已有额度 else '去充值'
        return 按钮(
            子节点=文字,
            变体='primary',
            附加类='action',
            禁用=规格.是否忙碌 or (not 规格.已有额度 and not 规格.能充值),
            按下=自身.点击_主要按钮,
            额外属性={'data-dsh-css':样式模块},
        )

    def 次按钮(自身,规格:额度步规格)->元素:
        '次按钮的文字与禁用随额度变化'
        文字='去充值' if 规格.已有额度 else '下一步'
        return 按钮(
            子节点=文字,
            变体='outline',
            附加类='action laterAction',
            禁用=规格.是否忙碌 or (规格.已有额度 and not 规格.能充值),
            按下=自身.点击_次要按钮,
            额外属性={'data-dsh-css':样式模块},
        )
