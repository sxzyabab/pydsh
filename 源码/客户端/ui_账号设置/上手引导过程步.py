'选择要看到多少工作过程。方向键在三个选项间移动'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,h1,img,p,span,元素
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式
lazy from ..ui_基础界面组件 import 组件
lazy from .上手引导状态 import 引导变了
lazy from .上手引导插图 import 插图地址工具
lazy from .样式_桌面上手引导 import 样式模块,所有样式 as 桌面样式

__all__=['上手引导过程步','过程选项','过程步规格','过程步规格工具','所有样式']

所有样式=(*桌面样式,*按钮样式)


@数据类(frozen=True)
class 过程选项规格:
    '一张过程选项的固定内容'
    选项值:str
    标题:str
    说明:str
    图标:str
    尺寸:int


过程选项=(
    过程选项规格(
        选项值='compact',
        标题='聚焦结果',
        说明='只看结果，保持界面简洁明了',
        图标='onboarding-compact.svg',
        尺寸=40,
    ),
    过程选项规格(
        选项值='standard',
        标题='关键细节',
        说明='结果优先，仅展示重要步骤和关键操作',
        图标='onboarding-standard.svg',
        尺寸=36,
    ),
    过程选项规格(
        选项值='detailed',
        标题='完整过程',
        说明='查看完整工作过程，方便调试和排查问题',
        图标='onboarding-detailed.svg',
        尺寸=36,
    ),
)


@数据类(frozen=True)
class 过程步规格:
    '''一步过程选择的只读形状。
    process 缺席或 None 表示还没选；
    busy 缺席按 False；
    onSelect、onComplete 缺席就不响应。
    '''
    当前:str|None=None
    是否忙碌:bool=False
    选择过程:可调用|None=None
    进入:可调用|None=None


class 过程步规格工具:
    '过程步份额的读取'

    @staticmethod
    def 读过程步规格(属性:dict)->过程步规格:
        '外部份额只在这里读一次'
        if type(属性) is not dict:
            raise TypeError('上手引导过程步份额必须是 dict')
        return 过程步规格(
            当前=属性.get('process'),
            是否忙碌=bool(属性.get('busy')),
            选择过程=属性.get('onSelect'),
            进入=属性.get('onComplete'),
        )


class 上手引导过程步(组件):
    '三个单选。选了才能进入应用'
    __样式表__=所有样式
    __监听事件__=(引导变了,)#父级只换份额，画由这一层自己刷

    def 渲染(自身)->元素:
        '标题、三张选项卡和进入按钮'
        规格=过程步规格工具.读过程步规格(自身.属性)
        题=h1({'id':'desktop-onboarding-title','tabIndex':-1},
            '你希望看到多少工作过程？')
        文=div({'data-dsh-css':样式模块,'class':'copy'},题,
            p({'data-dsh-css':样式模块,'class':'subtitle'},
                '这只会影响工作过程的展示方式，'
                '不会影响 DeepSeek Harness 的工作能力。'))
        钮列=[]
        for 选项 in 过程选项:
            钮列.append(自身.选项按钮(规格,选项))
        组=div({
            'data-dsh-css':样式模块,
            'class':'processCards',
            'role':'radiogroup',
            'aria-labelledby':'desktop-onboarding-title',
        },*钮列)
        if 规格.当前 is not None:
            动作盒=div({'data-dsh-css':样式模块,
                'class':'primaryAction'},自身.进入按钮(规格))
        else:
            动作盒=div({'data-dsh-css':样式模块,
                'class':'primaryAction'})
        return div({'data-dsh-css':样式模块,'class':'content process'},文,组,动作盒)

    def 选项按钮(自身,规格:过程步规格,选项:过程选项规格)->元素:
        '一张卡片。选中态与忙碌都写进这一轮描述'
        选中=规格.当前==选项.选项值
        可聚焦=选中 or (规格.当前 is None and 选项.选项值=='compact')
        属性={
            'data-dsh-css':样式模块,
            'class':'card selected' if 选中 else 'card',
            'type':'button',
            'role':'radio',
            'data-process':选项.选项值,
            'aria-checked':'true' if 选中 else 'false',
            'tabIndex':0 if 可聚焦 else -1,
            '被点击时':自身.点击_卡片(选项.选项值),
            '键按下时':自身.按键(选项.选项值),
        }
        if 规格.是否忙碌:
            属性['aria-disabled']='true'
        return button(属性,
            span({'data-dsh-css':样式模块,'class':'processIcon'},img({
                'src':插图地址工具.图地址(选项.图标),
                'width':str(选项.尺寸),
                'height':str(选项.尺寸),
                'alt':'',
            })),
            span({'data-dsh-css':样式模块,'class':'cardTitle'},
                选项.标题),
            span({'data-dsh-css':样式模块,'class':'cardDescription'},
                选项.说明),
        )

    def 点击_卡片(自身,选项取值:str)->可调用:
        '返回点中这张卡的处理器'
        def 点击_卡片(_事件:object=None):
            '不忙才选中'
            规格=过程步规格工具.读过程步规格(自身.属性)
            if 规格.是否忙碌:
                return
            if 规格.选择过程 is not None:
                规格.选择过程(选项取值)
        return 点击_卡片

    def 按键(自身,选项取值:str)->可调用:
        '返回方向键处理器'
        def 按下(事件:object):
            '把方向键交给相邻选项'
            规格=过程步规格工具.读过程步规格(自身.属性)
            if 规格.是否忙碌:
                return
            if 事件.key in ('ArrowRight','ArrowDown'):
                方向=1
            elif 事件.key in ('ArrowLeft','ArrowUp'):
                方向=-1
            else:
                return
            事件.preventDefault()
            现下标=0
            序号=0
            for 项 in 过程选项:
                if 项.选项值==选项取值:
                    现下标=序号
                    break
                序号=序号+1
            下一=过程选项[(现下标+方向+len(过程选项))%len(过程选项)]
            if 规格.选择过程 is not None:
                规格.选择过程(下一.选项值)
        return 按下

    def 进入(自身,_事件:object=None):
        '不忙才进入应用'
        规格=过程步规格工具.读过程步规格(自身.属性)
        if 规格.是否忙碌:
            return
        if 规格.进入 is not None:
            规格.进入()

    def 进入按钮(自身,规格:过程步规格)->元素:
        '有选择时才出现的进入按钮'
        额外={'data-dsh-css':样式模块}
        if 规格.是否忙碌:
            额外['aria-disabled']='true'
        return 按钮(
            子节点='进入应用',
            变体='primary',
            附加类='action',
            按下=自身.进入,
            额外属性=额外,
        )
