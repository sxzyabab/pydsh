'登记官方插件卡片正文和目录 Remote'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from .卡片 import 目录变了,插件卡片正文
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['目录状态','目录存储','挂载插件推荐','目录变了','获取智能体']


@数据类
class 目录状态:
    '按插件名记住的目录文本'
    目录表:dict


class 目录存储:
    '插件目录文本的唯一所有者。变化用 context 广播'
    事件名=目录变了

    def __init__(自身,上下文:上下文):
        '从空表开始'
        自身.上下文=上下文
        自身.状态=目录状态({})

    def 读快照(自身)->dict:
        '当前表'
        return 自身.状态.目录表

    def 设(自身,表:dict):
        '换一份表'
        自身.状态.目录表=表
        自身.上下文.广播(自身.事件名)


def 获取智能体(上下文:上下文,会话标识:object)->object|None:
    '把会话标识解析成这一棵树上的智能体。找不到则没有'
    return 上下文.agents.获取(会话标识)


def 登记正文(上下文:上下文):
    '目录文本按插件名记住。这一插件活着的时候都在'
    目录=目录存储(上下文)

    def 描述(会话标识:object,调用号:object)->dict|None:
        '读这一张卡片当前的目录文本'
        智能体=获取智能体(上下文,会话标识)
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

    def 正文(份额:dict)->插件卡片正文:
        '把目录存储并进框架份额'
        属性=dict(份额)
        属性.update(服务)
        return 插件卡片正文(属性)

    def 登记卡片()->object:
        '登记官方插件卡片正文'
        return 上下文.actionCards.登记({
            'action':'enable_official_plugin',
            'Body':正文,
        })

    上下文.副作用(登记卡片,'plugin-recommendations: card body')


def 挂载插件推荐(上下文:上下文,贡献:object=None):
    '登记正文。目录走同一上下文上的 pluginRecommendations'
    登记正文(上下文)
    return None
