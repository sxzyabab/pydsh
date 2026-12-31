'''回合计转尺。刻度按固定间距排，悬停给出提示与回复预览'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,text
lazy from ....ui_基础界面组件 import 组件
lazy from ..样式_回合导航器 import 样式模块,所有样式

__all__=[
    '回合导航器','导航项','导航规格','导航规格读取','所有样式',
]

间距=10


@数据类(frozen=True)
class 导航项:
    'turn 非整数则跳过。anchor.kind 为 loaded 才算已加载。prompt、response 非字符串当空串。'
    回合:int=0
    提示:str=''
    回复:str=''
    已加载:bool=False
    锚键:object=None
    锚序:object=None

    def 锚记(自身)->dict:
        '交回上层导航器期望的锚记录'
        if 自身.已加载:
            return {'kind':'loaded','key':自身.锚键}
        return {'kind':'unloaded','seq':自身.锚序}

    def 条目(自身)->dict:
        '交回上层导航器期望的轨条目'
        return {
            'turn':自身.回合,
            'prompt':自身.提示,
            'response':自身.回复,
            'anchor':自身.锚记(),
        }


@数据类(frozen=True)
class 导航规格:
    'items 非列表则空。activeTurn、busyTurn 缺席无当前与忙碌。onNavigate 缺席不跳转。'
    项表:tuple=()
    当前回合:object=None
    忙碌回合:object=None
    跳转:object=None


class 导航规格读取:
    '回合导航器份额的归一与刻度类名'
    @staticmethod
    def 读导航规格(属性:dict)->导航规格:
        '份额只在这里读一次，渲染只读字段'
        原项表=属性['items'] if 'items' in 属性 else None
        项表=[]
        if type(原项表) is list or type(原项表) is tuple:
            for 项 in 原项表:
                if type(项) is not dict:
                    continue
                回合=项['turn'] if 'turn' in 项 else None
                if type(回合) is not int:
                    continue
                锚=项['anchor'] if 'anchor' in 项 and type(项['anchor']) is dict else {}
                锚种=锚['kind'] if 'kind' in 锚 else None
                提示=项['prompt'] if 'prompt' in 项 else None
                回复=项['response'] if 'response' in 项 else None
                项表.append(导航项(
                    回合=回合,
                    提示=提示 if type(提示) is str else '',
                    回复=回复 if type(回复) is str else '',
                    已加载=锚种=='loaded',
                    锚键=锚['key'] if 'key' in 锚 else None,
                    锚序=锚['seq'] if 'seq' in 锚 else None,
                ))
        跳转=属性['onNavigate'] if 'onNavigate' in 属性 else None
        return 导航规格(
            项表=tuple(项表),
            当前回合=属性['activeTurn'] if 'activeTurn' in 属性 else None,
            忙碌回合=属性['busyTurn'] if 'busyTurn' in 属性 else None,
            跳转=跳转 if callable(跳转) else None,
        )

    @staticmethod
    def 刻度类(项:导航项,规格:导航规格,悬停:bool)->str:
        '已加载、当前回合、忙碌和预览各加一类'
        类名='mark'
        if not 项.已加载:
            类名=类名+' markUnloaded'
        if 项.回合==规格.当前回合:
            类名=类名+' markActive'
        if 项.回合==规格.忙碌回合:
            类名=类名+' markBusy'
        if 悬停:
            类名=类名+' markPreview'
        return 类名


class 回合导航器(组件):
    '转录右侧的回合刻度。点一下跳到那一回合'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，悬停序号留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.悬停序=None
        自身.项源=合并['items'] if 'items' in 合并 else None

    def 渲染(自身)->object:
        '刻度排在 marks 里，悬停时预览挂在 frame 内'
        #条目换成另一份就清掉悬停，序号出界也清
        规格=导航规格读取.读导航规格(自身.属性)
        新源=自身.属性['items'] if 'items' in 自身.属性 else None
        if 新源 is not 自身.项源:
            自身.项源=新源
            自身.悬停序=None
        if 自身.悬停序 is not None:
            if 自身.悬停序<0 or 自身.悬停序>=len(规格.项表):
                自身.悬停序=None

        #按下和进入时钉住当时的序号，避免循环变量被后面的轮次盖掉
        钮列=[]
        序=0
        for 项 in 规格.项表:
            def 点击_回合项(事件:object=None,钉序:int=序):
                '按按下时的序号跳'
                自身.跳(钉序)

            def 进入(事件:object=None,钉序:int=序):
                '按进入时的序号预览'
                自身.悬停(钉序)

            钮列.append(button({
                'type':'button',
                'class':导航规格读取.刻度类(项,规格,自身.悬停序==序),
                'data-dsh-css':样式模块,
                'aria-label':str(项.回合),
                '被点击时':点击_回合项,
                '鼠标进入时':进入,
                '鼠标离开时':自身.离开,
            },样式={'top':str(序*间距)+'px'}))
            序+=1
        刻=div({
            'class':'marks',
            'data-dsh-css':样式模块,
        },*钮列,样式={'height':str(max(0,len(规格.项表)*间距))+'px'})
        滚=div({'class':'scroller','data-dsh-css':样式模块},刻)
        子=[滚]
        预览=自身.计算预览(规格)
        if 预览 is not None:
            子.append(预览)
        return div({'class':'frame','data-dsh-css':样式模块},*子)

    def 计算预览(自身,规格:导航规格)->object:
        '预览里是提示和回复的前几行'
        序=自身.悬停序
        if 序 is None or 序<0 or 序>=len(规格.项表):
            return None
        项=规格.项表[序]
        return 回合预览(项.提示,项.回复)

    def 跳(自身,序号:int):
        '跳到这一回合'
        规格=导航规格读取.读导航规格(自身.属性)
        if 序号<0 or 序号>=len(规格.项表):
            return
        if 规格.跳转 is not None:
            规格.跳转(规格.项表[序号].条目())

    def 悬停(自身,序号:int):
        '鼠标进入某一刻度'
        if 序号<0 or 序号>=len(导航规格读取.读导航规格(自身.属性).项表):
            return
        自身.悬停序=序号
        自身.刷新()

    def 离开(自身,事件:object=None):
        '离开刻度就收起预览'
        if 自身.悬停序 is None:
            return
        自身.悬停序=None
        自身.刷新()


class 回合预览(div):
    '刻度上方的预览：提示与回复'

    def __init__(自身,提示:str,回复:str):
        super().__init__({
            'class':'preview',
            'data-dsh-css':样式模块,
        },
            div({
                'class':'previewPrompt',
                'data-dsh-css':样式模块,
            },text(提示)),
            div({
                'class':'previewResponse',
                'data-dsh-css':样式模块,
            },text(回复)))
