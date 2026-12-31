'挂上插件推荐卡片'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 挂载,卡片,解析,样式_卡片
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['挂载','卡片','解析','样式_卡片','插件推荐界面插件']


class 插件推荐界面插件:
    '挂上插件推荐卡片。返回卸除函数'
    依赖=['actionCards','pluginRecommendations','agents']
    可选依赖=['pluginNavigation']#详情入口要导航服务；缺了就只登记正文

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        目录=挂载.目录存储(上下文)

        def 描述(会话标识:object,调用号:object)->dict|None:
            '读这一张卡片当前的目录文本'
            智能体=上下文.agents.获取(会话标识)
            if 智能体 is None:
                return None
            return 上下文.pluginRecommendations.描述(智能体,调用号)

        def 打开详情(包名:object):
            '打开插件详情，不启用。导航服务缺席时什么也不做'
            导航=上下文.获取服务('pluginNavigation',False)
            if 导航 is not None:
                导航.openBundle(包名)

        服务={
            '目录存储':目录,
            'describe':描述,
            'openDetails':打开详情,
        }

        def 正文(份额:dict)->卡片.插件卡片正文:
            '把目录存储并进框架份额'
            属性=dict(份额)
            属性.update(服务)
            return 卡片.插件卡片正文(属性)

        def 登记卡片()->object:
            '登记官方插件卡片正文'
            return 上下文.actionCards.登记正文('enable_official_plugin',正文)

        上下文.副作用(登记卡片,'plugin-recommendations: card body')
        return None

default=插件推荐界面插件
