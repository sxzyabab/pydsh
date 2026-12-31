'''消息图标动作：复制、可选的分叉，以及日期时钟'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span,text
lazy from ....ui_基础界面组件 import 具名图标
lazy from ....样式工具 import 剪贴板工具
lazy from .....工具.线程调度 import 线程调度器#复制定时走进程内定时堆
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_渲染器 import 页面节点工具
lazy from .消息铬 import 消息时钟
lazy from ..钩子.用日历日 import 本地日
lazy from ..样式_消息图标动作 import 样式模块,所有样式

__all__=[
    '消息图标动作','图标动作规格','图标动作规格读取',
    '所有样式',
]

复制反馈毫秒=1000


@数据类(frozen=True)
class 图标动作规格:
    'text 非串复制空串。time 仅数值显示，clock 缺省 end。onBranch 非函数无按钮。branchUnavailable 真则禁用并说明。extraActions 为节点。usageAction 取用量格。'
    文本:str=''
    时刻:object=None
    时钟侧:str='end'
    附加类:str=''
    分叉:object=None
    分叉不可用:bool=False
    额外动作:object=None
    用量动作:object=None


class 图标动作规格读取:
    '消息图标动作份额的归一'
    @staticmethod
    def 读图标动作规格(属性:dict)->图标动作规格:
        '份额只在这里读一次，渲染只读字段'
        原文本=属性['text'] if 'text' in 属性 else None
        文本=原文本 if type(原文本) is str else ''
        原时刻=属性['time'] if 'time' in 属性 else None
        时刻=None
        if type(原时刻) is int or type(原时刻) is float:
            时刻=原时刻
        原侧=属性['clock'] if 'clock' in 属性 else None
        时钟侧=原侧 if type(原侧) is str and 原侧!='' else 'end'
        原类=属性['class'] if 'class' in 属性 else None
        附加类=原类 if type(原类) is str and 原类!='' else ''
        分叉=属性['onBranch'] if 'onBranch' in 属性 else None
        if not callable(分叉):
            分叉=None
        不可用=属性['branchUnavailable'] if 'branchUnavailable' in 属性 else False
        return 图标动作规格(
            文本=文本,
            时刻=时刻,
            时钟侧=时钟侧,
            附加类=附加类,
            分叉=分叉,
            分叉不可用=bool(不可用),
            额外动作=属性['extraActions'] if 'extraActions' in 属性 else None,
            用量动作=属性['usageAction'] if 'usageAction' in 属性 else None,
        )

    @staticmethod
    def 收子(值:object)->tuple:
        '把槽位结果收成页面节点。组件实例收它的坑，元素描述原样收'
        return tuple(页面节点工具.收集节点(值))

    @staticmethod
    def 计算分叉(规格:图标动作规格,实例号:int,点击分叉:可调用)->object:
        '有分叉回调才画。不可用时只留说明'
        if 规格.分叉 is None:
            return None
        标题='在新对话中分支'
        if 规格.分叉不可用:
            标题='仅可从已完成轮次的最后一条消息分支'
        钮属性={
            'type':'button',
            'class':'action',
            'data-dsh-css':样式模块,
            'aria-label':'在新对话中分支',
            'title':标题,
        }
        原因号='branch-reason-'+str(实例号)
        if 规格.分叉不可用:
            钮属性['aria-disabled']='true'
            钮属性['data-unavailable']='true'
            钮属性['aria-describedby']=原因号
        else:
            钮属性['被点击时']=点击分叉
        钮=button(钮属性,具名图标.分支16({}))
        if not 规格.分叉不可用:
            return 钮
        原因=span({
            'id':原因号,
            'class':'visuallyHidden',
            'data-dsh-css':样式模块,
        },text('仅可从已完成轮次的最后一条消息分支'))
        return span({},钮,原因)


class 消息图标动作(组件):
    '复制、可选的分叉，以及日期时钟'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，复制反馈留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已复制=False
        自身.复制中=False
        自身.定时=None

    def 渲染(自身)->object:
        '按时钟侧排复制、额外动作、分叉和用量'
        规格=图标动作规格读取.读图标动作规格(自身.属性)
        子=[]
        if 规格.时钟侧!='end' and 规格.时刻 is not None:
            子.append(时钟格(规格.时刻,'timeStart'))
        子.append(复制按钮(自身.已复制,自身.复制))
        子.extend(图标动作规格读取.收子(规格.额外动作))
        分叉=图标动作规格读取.计算分叉(规格,id(自身),自身.点击_分叉按钮)
        if 分叉 is not None:
            子.append(分叉)
        用量=规格.用量动作() if callable(规格.用量动作) else None
        if 规格.时钟侧=='end':
            结束子=[] if 用量 == None else [用量]
            if 规格.时刻 is not None:
                结束子.append(时钟格(规格.时刻,'timeEnd'))
            子.append(span({
                'class':'endInfo',
                'data-dsh-css':样式模块,
            },*结束子))
        elif 用量 != None:
            子.append(用量)
        类名='actions'
        if 规格.附加类!='':
            类名=类名+' '+规格.附加类
        return div({
            'class':类名,
            'data-dsh-css':样式模块,
            'data-clock':规格.时钟侧,
        },*子)

    def 复制(自身,事件:object=None):
        '成功后一秒换回复制图标。这段时间不再写一次'
        if 自身.已复制 or 自身.复制中:
            return
        自身.复制中=True
        好=剪贴板工具.写剪贴板(图标动作规格读取.读图标动作规格(自身.属性).文本)
        自身.复制中=False
        if 好 is False:
            return
        自身.已复制=True
        自身.刷新()
        自身.定时=线程调度器.排期(复制反馈毫秒,自身.还原)

    def 还原(自身):
        '一秒后恢复'
        自身.定时=None
        自身.已复制=False
        自身.刷新()

    def 点击_分叉按钮(自身,事件:object=None):
        '从这条消息分叉'
        规格=图标动作规格读取.读图标动作规格(自身.属性)
        if 规格.分叉 is not None:
            规格.分叉()

    def 拆除(自身):
        '卸掉复制成功的定时器'
        定时=自身.定时
        自身.定时=None
        if 定时 is not None:
            定时()
        super().拆除()


class 时钟格(span):
    '本地时钟文字'

    def __init__(自身,时刻:int|float,类名:str):
        文=消息时钟.格式化消息时钟(时刻,本地日.用日历日())
        super().__init__({'class':类名,'data-dsh-css':样式模块},text(文))


class 复制按钮(button):
    '复制和已复制只换图标和名字'

    def __init__(自身,已复制:bool,点击:可调用):
        文='复制成功' if 已复制 else '复制'
        图=具名图标.勾16({}) if 已复制 else 具名图标.复制16({})
        super().__init__({
            'type':'button',
            'class':'action',
            'data-dsh-css':样式模块,
            'aria-label':文,
            'title':文,
            '被点击时':点击,
        },图)

