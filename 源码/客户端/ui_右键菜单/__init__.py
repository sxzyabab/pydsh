'窗口里的菜单能力，和盖在壳上的浮层'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import math
lazy from types import SimpleNamespace as 简易命名空间
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from . import (
    存储,
    登记表,
    触发,
    目标键,
    视图,
    异常,
)
lazy from .异常 import 右键菜单错误
lazy from .存储 import 菜单存储
lazy from .登记表 import 菜单登记表
lazy from .触发 import 菜单位置
lazy from .目标键 import 目标工具
lazy from .视图 import 菜单浮层,弹窗通知,通知动作
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .登记表 import 菜单解析

__all__=[
    '存储','登记表','触发','目标键','视图','异常',
    '右键菜单配置','右键菜单界面插件','菜单存储',
    '右键菜单错误',
]


class 右键菜单配置(BaseModel):
    '每个提供方准备菜单的时限。未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    解析超时毫秒:int=Field(1000,alias='resolutionTimeoutMs',ge=1,description='每个提供方准备菜单的时限')


class 进行中的打开:
    '一次出现的解析与监听。换一次菜单就换一份'
    def __init__(自身,目标:object,位置:菜单位置,解析:菜单解析|None):
        自身.目标=目标
        自身.位置=位置
        自身.解析=解析


class 菜单服务:
    '共享弹窗的开关、提示与寿命。拆干净之后不再有反应'
    def __init__(自身,上下文:上下文):
        '建解析表和唯一的一份弹窗存储'
        自身.登记表=菜单登记表(自身.报失败)
        自身.存储=菜单存储(上下文)
        自身.序号=0
        自身.活动=None
        自身.已卸=False

    def 报失败(自身,说明:str|None=None):
        '贡献方出错时盖一条提示'
        自身.通知('操作失败，请重试' if 说明 is None else 说明)

    def 还活着(自身)->bool:
        '插件还在，页面才响应手势'
        return not 自身.已卸

    def 通知(自身,文本:str,成功:bool=False,动作:dict|None=None):
        '盖上一条提示。可选文字动作失败时用它自己的文字再提示'
        if 自身.已卸:
            return
        自身.序号=自身.序号+1
        编号=自身.序号
        条动作=None
        if 动作 is not None:
            条动作=通知动作(
                标签=动作['label'],
                回调=自身.动作回调(编号,动作),
            )
        自身.存储.提示(弹窗通知(
            编号=编号,
            文字=文本,
            成功=成功,
            动作=条动作,
        ))

    def 动作回调(自身,编号:int,动作:dict)->可调用:
        '这条还在才执行。失败用它自己的文字'
        def 点击_菜单项():
            '通知还在就执行这一条'
            快照=自身.存储.读快照()
            if 自身.已卸 or 快照.通知 is None:
                return
            if 快照.通知.编号!=编号:
                return
            自身.存储.提示(None)
            try:
                动作['run']()
            except Exception:
                #动作来自外部插件，失败只换成一条提示
                自身.通知(动作['failureLabel'])
        return 点击_菜单项

    def 取消打开(自身):
        '停掉还在等结果的那一次'
        记录=自身.活动
        if 记录 is None:
            return
        自身.活动=None
        if 记录.解析 is not None:
            记录.解析.拆除()

    def 打开(自身,目标:object,位置:菜单位置):
        '四点以内再点同一目标则关闭，否则换一次菜单'
        if 自身.已卸:
            return
        先前=自身.活动
        if 先前 is not None:
            距离=math.hypot(
                先前.位置.横坐标-位置.横坐标,先前.位置.纵坐标-位置.纵坐标)
            if 距离<=4 and 目标工具.菜单目标键(先前.目标)==目标工具.菜单目标键(目标):
                自身.关闭()
                return
        自身.取消打开()
        记录=进行中的打开(目标,位置,None)
        当前列=[]

        def 变了(条目列:list):
            '解析结果变了就换一份展示'
            当前列[:]=条目列
            if 自身.活动 is not 记录:
                return
            自身.存储.换条目(条目列)

        记录.解析=自身.登记表.解析(目标,变了)
        自身.活动=记录
        自身.存储.打开(目标,位置,tuple(当前列))

    def 关闭(自身):
        '关掉弹窗，并取消还在等的解析'
        if 自身.已卸:
            return
        自身.取消打开()
        自身.存储.关闭()

    def 清提示(自身):
        '清掉覆盖层上还留着的那条提示'
        if 自身.已卸:
            return
        自身.存储.提示(None)

    def 选择当前(自身,号:object):
        '选中后这次出现结束'
        if 自身.已卸:
            return
        记录=自身.活动
        if 记录 is None:
            return
        自身.活动=None
        自身.存储.关闭()
        记录.解析.选择(号)
        记录.解析.拆除()

    def 拆除(自身):
        '取消解析、关掉弹窗，登记表不再接新贡献'
        if 自身.已卸:
            return
        自身.已卸=True
        自身.取消打开()
        自身.存储.关闭()
        自身.登记表.拆除()


class 右键菜单界面插件:
    '提供 contextMenus，并把浮层挂到壳上'
    依赖=['slots','shortcuts']
    Config=右键菜单配置

    def __init__(自身,上下文:上下文,配置值:右键菜单配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        服务=菜单服务(上下文)

        def 寿命()->可调用:
            '插件卸下时取消解析并关掉弹窗'
            return 服务.拆除

        上下文.副作用(寿命,'右键菜单: 寿命')
        打开=服务.打开
        仍在=服务.还活着
        def 取触发属性(目标:object,处理器:dict|None=None)->dict:
            '把右键与按键并进描述属性。已有处理器先跑，它 preventDefault 后不再打开'
            if 处理器 is None:
                处理器={}
            if 目标 is None:
                return 处理器
            已有右键=处理器['上下文菜单时'] if '上下文菜单时' in 处理器 else None
            已有按键=处理器['键按下时'] if '键按下时' in 处理器 else None

            def 展示(事件:object,横坐标:int|float,纵坐标:int|float):
                '捕获目标后再打开。插件已卸则不动'
                if 事件.defaultPrevented or not 仍在():
                    return
                捕获=目标() if callable(目标) else 目标
                事件.preventDefault()
                事件.stopPropagation()
                当前=事件.currentTarget
                if 当前 != None and 当前.focus != None:
                    当前.focus()
                打开(捕获,菜单位置(横坐标,纵坐标))

            def 右键(事件:object):
                '坐标为 0,0 时改用触发元素的下沿'
                if callable(已有右键):
                    已有右键(事件)
                横坐标=事件.clientX
                纵坐标=事件.clientY
                if 横坐标==0 and 纵坐标==0:
                    当前=事件.currentTarget
                    if 当前 != None and 当前.getBoundingClientRect != None:
                        矩形=当前.getBoundingClientRect()
                        展示(事件,矩形.left,矩形.bottom)
                        return
                展示(事件,横坐标,纵坐标)

            def 按键(事件:object):
                'ContextMenu 或 Shift+F10。重复、组合输入、修饰键都不动'
                if callable(已有按键):
                    已有按键(事件)
                if 事件.defaultPrevented or 事件.repeat:
                    return
                原生=事件.nativeEvent
                if 原生 != None and 原生.isComposing:
                    return
                if 事件.ctrlKey or 事件.altKey or 事件.metaKey:
                    return
                键=事件.key
                if 键!='ContextMenu' and not (键=='F10' and 事件.shiftKey):
                    return
                当前=事件.currentTarget
                if 当前 == None or 当前.getBoundingClientRect == None:
                    return
                矩形=当前.getBoundingClientRect()
                展示(事件,矩形.left,矩形.bottom)

            合并=dict(处理器)
            if 'tabIndex' not in 合并 or 合并['tabIndex'] is None:
                合并['tabIndex']=0
            合并['上下文菜单时']=右键
            合并['键按下时']=按键
            合并['data-context-menu-trigger']=''
            return 合并
        绑定={'getTriggerProps':取触发属性}
        右键菜单=简易命名空间(
            register=服务.登记表.登记,
            resolve=服务.登记表.解析,
            notify=服务.通知,
            close=服务.关闭,
            open=服务.打开,
            getTriggerProps=绑定['getTriggerProps'],
        )
        上下文.提供服务('contextMenus',右键菜单)

        def 注入(*位置参数:object)->dict:
            '浮层拿菜单存储与快捷键目录。关闭、选择与清提示仍是回调'
            return {
                '存储':服务.存储,
                '快捷键':上下文.shortcuts,
                'close':服务.关闭,
                'select':服务.选择当前,
                '清提示':服务.清提示,
            }

        def 挂浮层()->object:
            '登记到壳的覆盖层'
            return 上下文.slots.register({
                'name':'shell.overlay',
                'id':'context-menu',
                'children':{
                    'contextMenu.icon':{
                        'kind':'keyed','scope':'root','inline':True,
                    },
                },
                'inject':注入,
            },菜单浮层)

        上下文.slots.inject('shell.overlay',挂浮层)

default=右键菜单界面插件
