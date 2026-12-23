'登记个性化页面卡片正文'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from .卡片正文 import 页面卡片正文
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['说明收起状态','说明收起存储','创建创建信息存储','创建推荐界面插件','创建说明变了']

创建说明变了='creation-recommendations/changed'#说明收起存储换值后广播


@数据类
class 说明收起状态:
    '这个浏览器是否已经收起过创建说明'
    已收起:bool=False


class 说明收起存储:
    '创建说明偏好的唯一所有者。变化用 context 广播'
    事件名=创建说明变了

    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=说明收起状态()

    def 读快照(自身)->bool:
        '是否已经收起'
        return 自身.状态.已收起

    def 收起(自身):
        '记住已经收起'
        自身.状态.已收起=True
        自身.上下文.广播(自身.事件名)


def 创建创建信息存储(上下文:上下文)->说明收起存储:
    '插件自己的偏好'
    return 说明收起存储(上下文)


class 创建推荐界面插件:
    '为 create_personalized_page 登记正文。说明是否收起记在这个浏览器里'
    依赖=['actionCards']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        说明偏好=创建创建信息存储(上下文)

        def 正文(份额:dict)->页面卡片正文:
            '带上这个浏览器的说明存储与收起动作'
            属性=dict(份额)
            属性['说明存储']=说明偏好
            属性['收回说明']=说明偏好.收起
            return 页面卡片正文(属性)

        def 登记正文()->object:
            '登记创建卡片正文'
            return 上下文.actionCards.登记({
                'action':'create_personalized_page',
                'Body':正文,
            })

        上下文.副作用(登记正文,'creation-recommendations: card body')

default=创建推荐界面插件
