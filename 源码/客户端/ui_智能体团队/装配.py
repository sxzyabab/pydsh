'智能体团队界面插件：登记命令回执、共享任务分区、模式开关与关闭确认'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 关闭确认
lazy from . import 命令回执
lazy from . import 任务板
lazy from . import 模式开关
lazy from . import 槽位
lazy from . import 状态
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '智能体团队界面插件',
]

分区顺序=250#共享任务排在环境分区之后，与上游泳道一致


class 智能体团队界面插件:
    '在会话里展示智能体团队的任务板与模式开关'
    依赖=['slots','sessions','agents','agentTeams']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '四条登记：命令回执、共享任务分区、模式开关与关闭确认'
        上下文=自身.上下文
        关闭请求=状态.关闭请求源(上下文)
        切换器=状态.团队切换器(上下文)

        def 登记回执()->object:
            '命令回执按命令名 team 挂进命令视图'
            return 上下文.slots.register({
                'name':槽位.槽名命令视图,
                'key':槽位.命令键,
            },命令回执.团队命令回执)

        上下文.slots.inject(槽位.槽名命令视图,登记回执)

        def 登记分区()->object:
            '共享任务分区。标题由面板从 label 取'
            def 标题()->str:
                '分区标题'
                return '共享任务'

            def 注入(会话标识:object,*位置参数:object)->dict:
                '分区体按这一场会话读投影'
                return {'会话面':上下文.sessions}

            return 上下文.slots.register({
                'name':槽位.槽名分区,
                'id':槽位.分区标识,
                'order':分区顺序,
                'label':标题,
                'inject':注入,
            },任务板.共享任务分区)

        上下文.slots.inject(槽位.槽名分区,登记分区)

        def 登记开关()->object:
            '撰写器尾部的团队开关'
            def 注入(会话标识:object,*位置参数:object)->dict:
                '开关、关闭请求与保存都按服务对象读'
                return {
                    '会话面':上下文.sessions,
                    '切换器':切换器,
                    '关闭请求':关闭请求,
                }

            return 上下文.slots.register({
                'name':槽位.槽名输入右,
                'id':槽位.模式开关标识,
                'inject':注入,
            },模式开关.模式开关徽标)

        上下文.slots.inject(槽位.槽名输入右,登记开关)

        def 登记确认()->object:
            '整页浮层上的关闭确认。请求带着会话标识，不依赖开关还在不在'
            def 注入(*位置参数:object)->dict:
                '确认与保存都按服务对象读'
                return {'关闭请求':关闭请求,'切换器':切换器}

            return 上下文.slots.register({
                'name':槽位.槽名浮层,
                'id':槽位.确认标识,
                'inject':注入,
            },关闭确认.关闭确认对话框)

        上下文.slots.inject(槽位.槽名浮层,登记确认)

default=智能体团队界面插件
