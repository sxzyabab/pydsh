'选择工作用途。两张卡片可以同时选'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,em,h1,img,input,label,p,span,元素
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式
lazy from ..ui_基础界面组件 import 文件类型字形
lazy from ..ui_基础界面组件 import 组件
lazy from .上手引导状态 import 引导变了
lazy from .上手引导插图 import 插图地址工具
lazy from .样式_桌面上手引导 import 样式模块,所有样式 as 桌面样式

__all__=['上手引导目的步','目的卡片','目的步规格','目的步规格工具','所有样式']

所有样式=(*桌面样式,*按钮样式)

办公种类=('word','ppt','excel','pdf','image')
开发种类=('typescript','javascript','sql','python','cpp')


@数据类(frozen=True)
class 目的卡片规格:
    '''一张用途卡的只读形状。
    purpose 缺席或 None 时按 development；
    checked 缺席按未选中；
    entering 缺席按没有入场动画；
    onToggle 缺席就不响应点击。
    '''
    用途:str='development'
    选中:bool=False
    入场:bool=False
    切换:可调用|None=None


class 目的卡片(元素):
    '一张可勾选的用途卡。刚选中时图标入场'
    def __init__(自身,属性:dict):
        '只把份额收成规格，不建节点'
        if type(属性) is not dict:
            raise TypeError('目的卡片份额必须是 dict')
        用途=属性.get('purpose')
        自身.规格=目的卡片规格(
            用途='development' if 用途 is None else 用途,
            选中=bool(属性.get('checked')),
            入场=bool(属性.get('entering')),
            切换=属性.get('onToggle'),
        )
        super().__init__({})

    def 构建(自身)->元素:
        '勾选框、标题、说明和顶上的图都在描述里'
        规格=自身.规格
        if 规格.用途=='office':
            题='办公与创作'
            述='编辑文档、整理数据和制作演示文稿等'
        else:
            题='代码与开发'
            述='修改代码、调试问题、运行命令和管理项目文件等'
        勾=span({'data-dsh-css':样式模块,'class':'indicator',
            'aria-hidden':'true'},描边图标集.勾描边({}))
        选=input({
            'type':'checkbox',
            'aria-label':题,
            'checked':规格.选中,
            '已变更时':自身.切换,
        })
        锚=label({'data-dsh-css':样式模块,'class':'cardCheckbox'},选,勾)
        #选中时画入场图标。没选中时用静态插图
        if 规格.选中:
            图标类='fileIcons'
            if 规格.入场:
                图标类=图标类+' iconsEntering'
            if 规格.用途=='office':
                种类=办公种类
            else:
                种类=开发种类
            图标节点=[]
            for 种 in 种类:
                图标节点.append(文件类型字形(类别=种,尺寸=28))
            顶=span({'data-dsh-css':样式模块,'class':图标类,
                'aria-hidden':'true'},*图标节点)
        else:
            图名='onboarding-office.svg'
            if 规格.用途!='office':
                图名='onboarding-code.svg'
            顶=img({
                'src':插图地址工具.图地址(图名),
                'width':40,
                'height':40,
                'alt':'',
            })
        类名='card'
        if 规格.选中:
            类名=类名+' selected'
        if 规格.用途=='office':
            类名=类名+' officeCard'
        return div({'data-dsh-css':样式模块,'class':类名},
            div({'data-dsh-css':样式模块,'class':'cardTop'},顶,锚),
            span({'data-dsh-css':样式模块,'class':'cardTitle'},题),
            span({'data-dsh-css':样式模块,'class':'cardDescription'},述),
        )

    def 切换(自身,事件:object=None):
        '把勾选变化交给父级'
        if 自身.规格.切换 is not None:
            自身.规格.切换()


@数据类(frozen=True)
class 目的步规格:
    '''一步用途选择的只读形状。
    purpose 缺席或 None 表示还没选；
    busy 缺席按 False；
    onSelect、onContinue 缺席就不响应。
    '''
    用途:str|None=None
    是否忙碌:bool=False
    选择:可调用|None=None
    继续:可调用|None=None


class 目的步规格工具:
    '目的步份额的读取'

    @staticmethod
    def 读目的步规格(属性:dict)->目的步规格:
        '外部份额只在这里读一次，渲染只读字段'
        if type(属性) is not dict:
            raise TypeError('上手引导目的步份额必须是 dict')
        return 目的步规格(
            用途=属性.get('purpose'),
            是否忙碌=bool(属性.get('busy')),
            选择=属性.get('onSelect'),
            继续=属性.get('onContinue'),
        )


class 上手引导目的步(组件):
    '办公和开发可以同时选。选了才能继续'
    __样式表__=所有样式
    __监听事件__=(引导变了,)#父级只换份额，画由这一层自己刷

    def __init__(自身,属性:dict):
        '两张卡的上一次选中态留到这一轮结束'
        super().__init__(属性)
        自身.上次办公=False
        自身.上次开发=False

    def 已选(自身,规格:目的步规格,值:str)->bool:
        '单独选中或两个都选都算这张卡选中'
        目的=规格.用途
        return 目的==值 or 目的=='both'

    def 渲染(自身)->元素:
        '标题、两张卡和继续按钮'
        规格=目的步规格工具.读目的步规格(自身.属性)
        题=h1({'id':'desktop-onboarding-title','tabIndex':-1},
            '你希望 ',
            em({'data-dsh-css':样式模块,'class':'brand'},
                'DeepSeek Harness'),
            ' 帮你做什么？',
        )
        文=div({'data-dsh-css':样式模块,'class':'copy'},题,
            p({'data-dsh-css':样式模块,'class':'subtitle'},
                '我们会根据你的选择调整界面和工具，'
                '以更适合你的工作方式。'))
        办公=自身.已选(规格,'office')
        开发=自身.已选(规格,'development')
        办公卡=目的卡片({
            'purpose':'office',
            'checked':办公,
            'entering':办公 and not 自身.上次办公,
            'onToggle':自身.点击_办公,
        })
        开发卡=目的卡片({
            'purpose':'development',
            'checked':开发,
            'entering':开发 and not 自身.上次开发,
            'onToggle':自身.点击_开发,
        })
        卡列=div({'data-dsh-css':样式模块,'class':'purposeCards'},
            办公卡,开发卡)
        if 规格.用途 is not None:
            动作槽=div({'data-dsh-css':样式模块,'class':'primaryAction'},
                自身.继续按钮(规格))
        else:
            动作槽=div({'data-dsh-css':样式模块,'class':'primaryAction'})
        自身.上次办公=办公
        自身.上次开发=开发
        return div({'data-dsh-css':样式模块,'class':'content purpose'},文,卡列,动作槽)

    def 切换(自身,目的取值:str):
        '点一下翻转这一张，再合成 office、development、both 或空'
        规格=目的步规格工具.读目的步规格(自身.属性)
        if 规格.是否忙碌:
            return
        办公=自身.已选(规格,'office')
        开发=自身.已选(规格,'development')
        if 目的取值=='office':
            办公=not 办公
        else:
            开发=not 开发
        if 办公 and 开发:
            结果='both'
        elif 办公:
            结果='office'
        elif 开发:
            结果='development'
        else:
            结果=None
        if 规格.选择 is not None:
            规格.选择(结果)

    def 点击_办公(自身):
        '翻转办公'
        自身.切换('office')

    def 点击_开发(自身):
        '翻转开发'
        自身.切换('development')

    def 继续(自身):
        '不忙才继续'
        规格=目的步规格工具.读目的步规格(自身.属性)
        if 规格.是否忙碌:
            return
        if 规格.继续 is not None:
            规格.继续()

    def 继续按钮(自身,规格:目的步规格)->元素:
        '有选择时才出现的继续按钮'
        return 按钮(
            子节点='继续',
            变体='primary',
            附加类='action',
            禁用=规格.是否忙碌,
            按下=自身.继续,
            额外属性={'data-dsh-css':样式模块},
        )
