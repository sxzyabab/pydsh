'添加插件菜单里进入创造模式的一行'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,span
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from . import 预设名册
lazy from .样式_创建插件菜单项 import 样式模块,所有样式

__all__=[
    '样式模块标识','样式模块','所有样式','入口说明','入口说明实例','创建插件菜单项',
    '名册快照变了',
]

样式模块标识='创建插件菜单项样式'

名册快照变了='agent-preset/roster-changed'#名册存储换值后广播


@数据类(frozen=True)
class 入口说明:
    '标题与按名册状态换的几句说明'
    标题:str
    可用说明:str
    确认中:str
    不可用:str
    缺席:str


入口说明实例=入口说明(
    标题='让 Agent 创建插件',
    可用说明='进入创造模式，制作属于你的 DSH 插件',
    确认中='正在确认创造模式是否可用',
    不可用='创造模式当前不可用',
    缺席='当前配置未提供创造模式',
)


class 创建插件菜单项(组件):
    '添加插件菜单里进入创造模式的一行'
    必需份额=('名册存储','进入创造模式','onDismiss')
    __样式表__=所有样式
    __监听事件__=(名册快照变了,)

    def 渲染(自身)->object:
        '图标、标题与状态说明。不可用时按钮点不到'
        名册快照=自身.属性['名册存储'].读快照()
        状态=名册快照.状态
        if 状态=='未载入':
            说明=入口说明实例.确认中
        elif 状态=='就绪' and 预设名册.预设名册工具.是创造入口可用(名册快照) is True:
            说明=入口说明实例.可用说明
        elif 状态=='就绪':
            说明=入口说明实例.缺席
        else:
            说明=入口说明实例.不可用
        行属性={
            'type':'button','role':'menuitem','class':'menuItem','data-dsh-css':样式模块,
            'aria-label':入口说明实例.标题,'title':说明,
            '被点击时':自身.按下,
        }
        if 预设名册.预设名册工具.是创造入口可用(名册快照) is not True:
            行属性['disabled']=True
        return button(行属性,具名图标.智能体预设16({'size':14}),
            span({'class':'copy','data-dsh-css':样式模块},
                span({},入口说明实例.标题),
                span({'class':'description','data-dsh-css':样式模块,'title':说明},说明),
            ))

    def 按下(自身,_事件:object=None):
        '先关添加菜单，再进创造模式'
        自身.属性['onDismiss']()
        自身.属性['进入创造模式']()
