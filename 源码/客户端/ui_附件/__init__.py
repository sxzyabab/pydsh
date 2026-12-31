'浏览器附件插件：撰写栏条目，以及可以单独换掉的图片库'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 标注列表
lazy from . import 撰写附件
lazy from . import 消息图席
lazy from . import 拖放覆盖
lazy from . import 文件卡
lazy from . import 消息图
lazy from . import 附件轨
lazy from . import 异常
lazy from . import (
    样式_拖放覆盖,
    样式_文件卡,
    样式_附件轨,
    样式_消息图,
    样式_撰写附件,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '标注列表','撰写附件','消息图席',
    '样式_拖放覆盖','样式_文件卡','样式_附件轨','样式_消息图','样式_撰写附件',
    '附件界面插件',
]


class 附件界面插件:
    '登记撰写附件，以及共用图库和各处图片槽'
    依赖=['slots']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.slots.registerFactory({
            'name':'conversation.images.content',
            'scope':'root',
        },消息图席.消息图内容)

        def 登记撰写()->object:
            '输入区附件槽出现后登记撰写附件'
            return 上下文.slots.register({
                'name':'conversation.input.attachments',
            },撰写附件.撰写附件)

        上下文.slots.inject('conversation.input.attachments',登记撰写)

        def 登记图片(名:str)->object:
            '这一处图片槽出现后登记消息图席'
            def 放入()->object:
                '优先级 100，让官方图库盖过空位'
                return 上下文.slots.register({
                    'name':名,
                    'priority':100,
                },消息图席.消息图席)
            return 上下文.slots.inject(名,放入)

        登记图片('conversation.chat.message.images')
        登记图片('conversation.chat.user.images')
        登记图片('conversation.trajectory.images')
        登记图片('tool.call.images')

default=附件界面插件
