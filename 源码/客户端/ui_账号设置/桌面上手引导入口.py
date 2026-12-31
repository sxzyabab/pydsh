'shell.overlay 上的桌面引导入口：读引导与账号，决定盖不盖住工作区'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span,元素
lazy from ..ui_基础界面组件 import 按钮所有样式 as 按钮样式
lazy from ..ui_基础界面组件 import 组件
lazy from .登记环境 import 账号变了
lazy from .上手引导状态 import 引导变了
lazy from .上手引导表面 import 上手引导表面
lazy from .桌面上手引导 import 桌面上手引导
lazy from .样式_桌面上手引导 import 样式模块,所有样式 as 桌面样式
lazy from .样式_上手引导表面 import 所有样式 as 表面样式
lazy from ...工具.线程调度 import 线程调度器#退出计时走进程内定时堆

__all__=['桌面上手引导入口','入口规格','入口规格工具','所有样式']

所有样式=(*桌面样式,*按钮样式,*表面样式)


@数据类(frozen=True)
class 入口规格:
    '''桌面引导入口的只读形状。
    控制器交回引导快照；账号操作交回账号快照。
    setVisible 缺席时就不报告覆盖状态。
    update、complete、retry、openPlatformPage 缺席时不交给引导。
    '''
    取引导:可调用|None=None
    取账号:可调用|None=None
    设可见:可调用|None=None
    更新:可调用|None=None
    完成:可调用|None=None
    重试:可调用|None=None
    打开平台页:可调用|None=None


@数据类(frozen=True)
class 引导入口本轮:
    '这一轮盖不盖住、盖哪一份引导、以及账号快照'
    载入:bool
    显示:object
    账号:object


class 入口规格工具:
    '桌面引导入口份额与快照读取'

    @staticmethod
    def 读入口规格(属性:dict)->入口规格:
        '外部份额只在这里读一次，渲染只读字段'
        if type(属性) is not dict:
            raise TypeError('桌面上手引导入口份额必须是 dict')
        控制器=属性['控制器']
        return 入口规格(
            取引导=控制器.读快照,
            取账号=属性['账号操作'].读账号,
            设可见=属性.get('setVisible'),
            更新=属性.get('update'),
            完成=属性.get('complete'),
            重试=属性.get('retry'),
            打开平台页=属性.get('openPlatformPage'),
        )

    @staticmethod
    def 读键(记录:object,键:str)->object:
        '字典里读一个键。缺席或不是字典时返回 None'
        if type(记录) is not dict:
            return None
        return 记录.get(键)

    @staticmethod
    def 读快照(读:可调用|None)->dict:
        '读函数交回整份快照。缺席或不是字典时按空字典'
        if 读 is None:
            return {}
        值=读()
        if type(值) is not dict:
            return {}
        return 值


class 桌面上手引导入口(组件):
    '读引导和账号。完成后短暂留着退出动画'
    __样式表__=所有样式
    需要页面能力=True#桌面桥、减动效查询与退出计时都要页面
    必需份额=('账号操作','控制器')
    __监听事件__=(引导变了,账号变了)

    def __init__(自身,属性:dict):
        '退出状态与定时器留在实例上'
        super().__init__(属性)
        自身.上次可见=None
        自身.退出=False
        自身.定时=None
        自身.已声明=False
        自身.本轮=None

    def 减动效(自身)->bool:
        '用户要求减少动态效果时不播退出动画'
        return 自身.属性['页面能力'].媒体查询命中('(prefers-reduced-motion: reduce)')

    def 声明桥(自身,可见:object):
        '可见性变化时本应通知桌面桥。页面能力还没有这个方法，所以不发'
        自身.已声明=False

    def 读本轮(自身)->引导入口本轮:
        '算这一轮该显示哪一步、要不要退出动画'
        规格=入口规格工具.读入口规格(自身.属性)
        状态=入口规格工具.读快照(规格.取引导)
        账号=入口规格工具.读快照(规格.取账号)
        可见状态=入口规格工具.读键(状态,'visible')
        自身.声明桥(可见状态)
        视图=入口规格工具.读键(账号,'view')
        已登录=isinstance(视图,dict) and 入口规格工具.读键(视图,'status')=='credential-stored'
        进度=入口规格工具.读键(状态,'progress')
        步=入口规格工具.读键(进度,'step')
        状态种类=入口规格工具.读键(状态,'status')
        完成=not 可见状态 and 步=='done' and 已登录
        待完成=完成 and 状态种类=='saving'
        已完成=完成 and 状态种类=='ready'
        if 可见状态:
            自身.上次可见=状态
        elif not 已完成 and not 待完成:
            自身.上次可见=None
        #完成且没开减动效时，先留着上一步播退出，到点再清
        退出=已完成 and 自身.上次可见 is not None and not 自身.减动效()
        if 退出 and not 自身.退出:
            自身.退出=True
            自身.停定时()
            自身.定时=线程调度器.排期(180,自身.结束退出)
        elif not 退出:
            自身.退出=False
        if 可见状态:
            显示=状态
        elif 退出 or 待完成:
            显示=自身.上次可见
        else:
            显示=None
        盖住=显示 is not None or 状态种类=='loading'
        if 规格.设可见 is not None:
            规格.设可见(盖住)
        if 显示 is None:
            return 引导入口本轮(载入=状态种类=='loading',显示=None,账号=账号)
        展示=显示
        if 待完成:
            展示=dict(显示)
            展示['status']='saving'
        return 引导入口本轮(载入=False,显示=展示,账号=账号)

    def 子组件(自身)->tuple:
        '载入时不出引导，显示时挂一整棵引导'
        本轮=自身.读本轮()
        自身.本轮=本轮
        if 本轮.显示 is None:
            return ()
        规格=入口规格工具.读入口规格(自身.属性)
        return (('引导',桌面上手引导,{
            'state':本轮.显示,
            'account':本轮.账号,
            'exiting':自身.退出,
            'update':规格.更新,
            'complete':规格.完成,
            'retry':规格.重试,
            'openPlatformPage':规格.打开平台页,
        }),)

    def 渲染(自身)->元素|None:
        '整页遮罩就是这一层。载入中只有一句'
        本轮=自身.本轮
        if 本轮 is None or (本轮.显示 is None and not 本轮.载入):
            return span({'style':'display:contents'})
        if 本轮.载入:
            return 上手引导表面(
                div({'data-dsh-css':样式模块,'class':'loading','role':'status'},
                    '正在加载设置…'),
                False)
        return 自身.取坑('引导')

    def 结束退出(自身):
        '退出动画结束'
        自身.退出=False
        自身.上次可见=None
        自身.定时=None
        自身.刷新()

    def 停定时(自身):
        '撤掉还没到点的退出计时'
        定时=自身.定时
        if 定时 is not None:
            自身.定时=None
            定时()

    def 拆除(自身):
        '卸下退出计时'
        自身.停定时()
        super().拆除()
