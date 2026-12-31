'跳过充值或跳过设置前的确认'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,h2,p,元素
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式
lazy from ..ui_基础界面组件 import (
    模态规格,模态样式模块 as 模态模块,模态样式表,
)
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 组件
lazy from .上手引导状态 import 引导变了
lazy from .样式_桌面上手引导 import 样式模块,所有样式 as 桌面样式

__all__=['上手引导确认','确认规格','确认规格工具','所有样式']

所有样式=(*桌面样式,*按钮样式,*模态样式表)


class 确认规格工具:
    '确认框份额与次按钮文案'

    @staticmethod
    def 次动作文(种类:str)->tuple:
        '次按钮的回调名和按钮文字。额度两类都是「知道了」'
        if 种类=='credit-skip':
            return 'onSkip','我知道了'
        if 种类=='credit':
            return 'onContinue','我知道了'
        return 'onContinueSetup','继续设置'

    @staticmethod
    def 读确认规格(属性:dict)->确认规格:
        '外部份额只在这里读一次，渲染只读字段'
        if type(属性) is not dict:
            raise TypeError('上手引导确认份额必须是 dict')
        种类=属性.get('kind')
        return 确认规格(
            种类='credit' if 种类 is None else 种类,
            是否忙碌=bool(属性.get('busy')),
            能充值=bool(属性.get('canRecharge')),
            关闭=属性.get('onClose'),
            继续设置=属性.get('onContinueSetup'),
            继续=属性.get('onContinue'),
            去充值=属性.get('onRecharge'),
            跳过=属性.get('onSkip'),
        )


@数据类(frozen=True)
class 确认规格:
    '''一份确认框的只读形状。
    kind 缺席或 None 时按 credit；只有 skip 走跳过设置。
    busy 缺席按 False。
    canRecharge 缺席按不能充值。
    onClose、onContinueSetup、onContinue、onRecharge、onSkip
    缺席就不响应。
    '''
    种类:str='credit'
    是否忙碌:bool=False
    能充值:bool=False
    关闭:可调用|None=None
    继续设置:可调用|None=None
    继续:可调用|None=None
    去充值:可调用|None=None
    跳过:可调用|None=None


class 上手引导确认(组件):
    '额度确认和跳过设置确认。整棵对话框由本层直接造，模态样式随 __样式表__ 上页面'
    __样式表__=所有样式
    __监听事件__=(引导变了,)#父级只换份额，画由这一层自己刷

    def 渲染(自身)->元素:
        '遮罩与对话框。正文是确认内容，页脚没有：动作按钮由确认内容自己给'
        规格=确认规格工具.读确认规格(自身.属性)
        框规格=模态规格.从份额({
            'open':True,
            'headless':True,
            'title':'',
            'class':'dialog',
            'onClose':自身.点击_关闭按钮,
        })
        return div({'class':'root','data-dsh-css':模态模块},
            *框规格.拼对话框(自身.点击_关闭按钮,自身.确认内容(规格)))

    def 确认内容(自身,规格:确认规格)->元素:
        '标题、说明、关闭钮和两个动作按钮'
        额度=规格.种类!='skip'
        if 额度:
            标题='暂时跳过充值？'
            说明=(
                '没有可用额度时，DeepSeek Harness 将无法开始新的任务。'
                '你可以稍后前往 设置 → 账号与余额 进行充值。'
            )
        else:
            标题='跳过设置？'
            说明=(
                '你可以随时前往 设置 → 通用设置 中调整工作过程、'
                '性能与用量展示方式或开启代码工作工具。'
            )
        _键,次文=确认规格工具.次动作文(规格.种类)
        关钮=button({
            'data-dsh-css':样式模块,
            'class':'confirmationClose',
            'type':'button',
            'aria-label':'关闭',
            '被点击时':自身.点击_关闭按钮,
        },描边图标集.关闭描边({'size':14}))
        return div({'data-dsh-css':样式模块,'class':'confirmation'},
            div({'data-dsh-css':样式模块,'class':'confirmationHeading'},
                h2({},标题),关钮),
            p({},说明),
            div({'data-dsh-css':样式模块,'class':'confirmationActions'},
                自身.次按钮(规格,次文),自身.主按钮(规格,额度)),
        )

    def 次按钮(自身,规格:确认规格,文字:str)->元素:
        '按种类走次动作'
        return 按钮(
            子节点=文字,
            变体='outline',
            附加类='dialogButton',
            禁用=规格.是否忙碌,
            按下=自身.点击_次要按钮,
            额外属性={'data-dsh-css':样式模块},
        )

    def 主按钮(自身,规格:确认规格,额度:bool)->元素:
        '额度去充值，跳过则进入应用'
        if 额度:
            文字='前往充值'
        else:
            文字='进入应用'
        return 按钮(
            子节点=文字,
            变体='primary',
            附加类='dialogButton',
            禁用=规格.是否忙碌 or (额度 and not 规格.能充值),
            按下=自身.点击_主要按钮,
            额外属性={'data-dsh-css':样式模块},
        )

    def 点击_关闭按钮(自身,_事件:object=None):
        '关闭确认'
        规格=确认规格工具.读确认规格(自身.属性)
        if 规格.关闭 is not None:
            规格.关闭()

    def 点击_次要按钮(自身,_事件:object=None):
        '按种类走次动作'
        规格=确认规格工具.读确认规格(自身.属性)
        键,_文=确认规格工具.次动作文(规格.种类)
        if 键=='onSkip':
            回调=规格.跳过
        elif 键=='onContinue':
            回调=规格.继续
        else:
            回调=规格.继续设置
        if 回调 is not None:
            回调()

    def 点击_主要按钮(自身,_事件:object=None):
        '额度去充值，跳过则进入应用'
        规格=确认规格工具.读确认规格(自身.属性)
        if 规格.种类!='skip':
            回调=规格.去充值
        else:
            回调=规格.跳过
        if 回调 is not None:
            回调()
