'会话面板：页眉开关、聊天侧栏面板、环境分区与工作目录行'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from . import (
    元素标识,
    图标,
    槽位,
    分区,
    可见性,
    环境分区,
    会话面板,
    会话面板开关,
    项目行,
    面板详情,
    面板折叠,
    样式_项目行,
    样式_面板详情,
    样式_会话面板开关,
    样式_会话面板,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '会话面板界面插件','元素标识','图标','槽位','分区','可见性',
    '环境分区','会话面板','会话面板开关','项目行','面板详情','面板折叠',
    '样式_项目行','样式_面板详情','样式_会话面板开关','样式_会话面板',
]


class 会话面板界面插件:
    '登记折叠与详情工厂、页眉开关、侧栏面板、环境分区与工作目录行'
    依赖=['slots','dshHomePath','sessions','workspaceRegistry']#槽登记、宿主家目录、会话列表与工作区列表

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 订状态(监听:可调用)->可调用:
            '会话面板可见性变了就通知'
            def 变化(*_忽略:object):
                '广播不带载荷，转成无参回调'
                监听()
            return 上下文.监听('session-panel/changed',变化)

        状态=可见性.会话面板状态(上下文,订状态)

        def 挂状态()->可调用:
            '卸下插件时停跟随并卸掉探针'
            def 拆():
                '停跟随并卸掉全部探针'
                状态.拆除()
            return 拆

        上下文.副作用(挂状态,'ui-session-panel: panel state')
        分区源=分区.分区源(上下文)

        def 取宿主()->dict:
            '本进程就是宿主。家目录由 dshHomePath 给出'
            家=上下文.dshHomePath
            if callable(家):
                家=家()
            return {'home':家,'isLoopback':True}

        def 切换(会话标识:object):
            '开关翻一次这一会话的可见性'
            状态.切换(会话标识)

        def 登记工厂():
            '折叠与详情两个工厂'
            上下文.slots.registerFactory({'name':槽位.工厂折叠,'scope':'root'},面板折叠.面板折叠)
            上下文.slots.registerFactory({'name':槽位.工厂详情,'scope':'root'},面板详情.面板详情)

        上下文.副作用(登记工厂,'ui-session-panel: factories')

        def 登记开关()->object:
            '页眉里显示或隐藏面板的开关'

            def 注入(*位置参数:object)->dict:
                '这一会话的可见性、可停靠与翻开关'
                return {
                    '状态':状态,
                    'toggle':切换,
                }
            return 上下文.slots.register({
                'name':槽位.槽名页眉工具,
                'id':'session-panel',
                'order':-10,
                'children':{槽位.槽名指示:{'kind':'list','scope':'session','inline':True}},
                'inject':注入,
            },会话面板开关.会话面板开关)

        上下文.slots.inject(槽位.槽名页眉工具,登记开关)

        def 登记面板()->object:
            '聊天视图侧栏里的面板，并声明分区与环境行的子洞'

            def 注入(会话标识:object,*位置参数:object)->dict:
                '这一会话的可见性、分区名册与探针'

                def 建探针引用(传入标识:object,探针:object)->可调用:
                    '挂上探针元素才开始量宽'
                    return 状态.建探针引用(传入标识,探针)

                return {
                    '状态':状态,
                    '分区':分区源,
                    'createProbeRef':建探针引用,
                }
            return 上下文.slots.register({
                'name':槽位.槽名侧栏,
                'children':{
                    槽位.槽名分区:{'kind':'list','scope':'session'},
                    槽位.槽名分区动作:{'kind':'keyed','scope':'session'},
                },
                'inject':注入,
            },会话面板.会话面板)

        上下文.slots.inject(槽位.槽名侧栏,登记面板)

        def 登记环境分区()->object:
            '内建环境分区，环境行由它自己的洞画'

            def 标签()->str:
                '分区标题'
                return '环境'
            return 上下文.slots.register({
                'name':槽位.槽名分区,
                'id':槽位.环境分区标识,
                'order':0,
                'label':标签,
                'children':{槽位.槽名环境行:{'kind':'list','scope':'session'}},
            },环境分区.环境分区)

        上下文.slots.inject(槽位.槽名分区,登记环境分区)

        def 登记项目行()->object:
            '环境分区里的工作目录行'

            def 注入(*位置参数:object)->dict:
                '宿主、会话与工作区列表都按服务对象读，登记时不冻住'
                return {
                    '会话面':上下文.sessions,
                    '工作区':上下文.workspaceRegistry,
                    '宿主信息':取宿主(),
                }
            return 上下文.slots.register({
                'name':槽位.槽名环境行,
                'id':'project',
                'order':0,
                'inject':注入,
            },项目行.项目行)

        上下文.slots.inject(槽位.槽名环境行,登记项目行)

default=会话面板界面插件

