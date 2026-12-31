'轨迹视图插件：会话轨迹目标、定义与视图页签'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    异常,
    支撑,
    节点定义,
    表格,
    视图,
)
lazy from .异常 import 轨迹错误
lazy from .支撑 import 约定
lazy from .节点定义.助手定义 import 助手定义
lazy from .节点定义.压缩定义 import 压缩定义
lazy from .节点定义.工具定义 import 工具定义
lazy from .节点定义.消息定义 import 消息定义
lazy from .节点定义.请求头定义 import 请求头定义
lazy from .视图.轨迹视图 import 轨迹视图
lazy from .视图.轨迹视图辅助 import 实际时长存储
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['异常','支撑','节点定义','表格','视图','轨迹界面插件']


class 轨迹页签:
    '会话视图环上的轨迹页签：注入这一会话的读取、时长开关与历史动作'
    @staticmethod
    def 挂(上下文:上下文,时长存储:实际时长存储):
        '登记 conversation.view 上的轨迹页签'
        def 挂视图()->object:
            '视图环上的轨迹页签'
            return 上下文.slots.register({
                'name':'conversation.view',
                'id':'trajectory',
                'order':10,
                'label':轨迹页签.标题,
                'children':{'conversation.trajectory.images':{'kind':'single','scope':'session'}},
                'inject':轨迹页签.注入处理(上下文,时长存储),
            },轨迹视图)
        上下文.slots.inject('conversation.view',挂视图)

    @staticmethod
    def 标题()->str:
        '页签标题'
        return '轨迹'

    @staticmethod
    def 注入处理(上下文:上下文,时长存储:实际时长存储)->可调用:
        '这一会话的轨迹读取、时长开关与历史动作'
        def 注入(会话标识:object,*位置参数:object)->dict:
            '页签实例的份额'
            绑定=上下文.sessions.binding(会话标识)
            if 绑定 is None:
                raise 轨迹错误('ui-trajectory: session "'+str(会话标识)+'" is unavailable')
            加载图片=轨迹页签.加载图片(上下文,会话标识)
            加载图片.peek=轨迹页签.看图片(上下文,会话标识)
            return {
                '轨迹':上下文.uiConversation.binding(绑定).target('trajectory'),
                '会话':绑定.session,
                '时长':时长存储,
                'loadOlder':轨迹页签.加载更早(绑定),
                'loadImage':加载图片,
            }
        return 注入

    @staticmethod
    def 加载更早(绑定:object)->可调用:
        '再要一页更早历史。会话没有更早的了就报耗尽'
        def 加载()->str:
            '向会话要一页更早历史'
            绑定.session.loadOlder()
            return 'grew' if 绑定.session.读快照().还有更早 else 'exhausted'
        return 加载

    @staticmethod
    def 加载图片(上下文:上下文,会话标识:object)->可调用:
        '按会话取图片地址'
        def 加载(附件:object)->str:
            '取一张图片的地址'
            return 上下文.uiConversation.imageUrl(会话标识,附件)
        return 加载

    @staticmethod
    def 看图片(上下文:上下文,会话标识:object)->可调用:
        '已经有的图片地址'
        def 窥视(附件:object)->str|None:
            '只看已有的地址'
            return 上下文.uiConversation.peekImageUrl(会话标识,附件)
        return 窥视


class 轨迹界面插件:
    '登记轨迹定义、会话视图与视图页签'
    依赖=['slots','sessions','uiConversation']#页签、分页与会话目标

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        消息定义.登记(上下文)
        请求头定义.登记(上下文)
        助手定义.登记(上下文)
        工具定义.登记(上下文)
        压缩定义.登记(上下文)
        约定.轨迹视图.登记(上下文)
        时长存储=实际时长存储(上下文)#本页的实测时长开关
        轨迹页签.挂(上下文,时长存储)


default=轨迹界面插件
