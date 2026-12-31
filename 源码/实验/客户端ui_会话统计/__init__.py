'会话统计页签：六个事件定义、stats 目标与视图页签'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    压缩,
    合计,
    定义,
    快照构建,
    折叠,
    折叠文本,
    事件,
    格式,
    触发列,
    工具详情,
    表格件,
    统计表,
    统计视图,
    汇总,
    用量,
    样式_统计,
    滚动分页,
)
lazy from .定义 import 登记统计定义
lazy from .快照构建 import 登记统计会话视图,统计源 as 统计快照源
lazy from .统计视图 import 统计视图 as 统计视图组件
lazy from collections.abc import Callable as 可调用
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '会话统计界面插件',
]

class 会话统计界面插件:
    '登记统计定义、会话视图与视图页签'
    依赖=['slots','sessions','uiConversation']#页签、分页与视图目标

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        源表={}#绑定身份到统计快照源

        def 统计源(绑定:object)->object:
            '每个绑定一份统计快照源'
            已有=源表.get(id(绑定))
            if 已有 is not None:
                return 已有
            目标=上下文.uiConversation.binding(绑定).target('stats')
            源=统计快照源(目标)
            源表[id(绑定)]=源

            def 拆源():
                '绑定拆掉时忘掉这一份'
                源表.pop(id(绑定),None)
            绑定.ctx.副作用(拆源,'client-ui-stats: view source')
            return 源

        登记统计定义(上下文)
        登记统计会话视图(上下文)

        def 挂视图()->可调用:
            '视图环上的统计页签'

            def 注入(会话标识:str,*位置参数:object)->dict:
                '这一会话的统计快照与翻页'
                绑定=上下文.sessions.binding(会话标识)
                if 绑定 is None:
                    raise RuntimeError('client-ui-stats: session "'+str(会话标识)+'" is unavailable')
                源=统计源(绑定)

                def 加载更早()->str:
                    '内核日志一次给全，翻页接口照走一次后按 hasMore 报'
                    绑定.session.loadOlder()
                    return 'grew' if 绑定.session.读快照().还有更早 else 'exhausted'

                def 加载图片(附件:object)->object:
                    '按会话取图片地址'
                    return 上下文.uiConversation.imageUrl(会话标识,附件)
                return {
                    '统计':源,
                    '统计投影':绑定.session.projections.面('sessionStats'),
                    '用量投影':绑定.session.projections.面('tokenUsage'),
                    'loadOlder':加载更早,
                    'loadImage':加载图片,
                }

            def 标签()->str:
                '页签标题'
                return '统计'

            return 上下文.slots.register({
                'name':'conversation.view',
                'id':'stats',
                'order':40,
                'label':标签,
                'inject':注入,
            },统计视图组件)

        上下文.slots.inject('conversation.view',挂视图)

default=会话统计界面插件
