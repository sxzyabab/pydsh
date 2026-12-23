'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文
__all__=['工具定义工具']


class 工具定义工具:
    '计划工具共用的副作用登记与输出模式'
    @staticmethod
    def 登记(上下文:上下文,工具:object)->可调用:
        '副作用体返回工具登记的拆除器'
        def 挂上():
            '登记并在卸下时摘掉'
            return 上下文.tools.登记(工具)
        return 挂上

    @staticmethod
    def 文本输出()->dict:
        '普通工具结果只有一段 content'
        return {
            'type':'object',
            'additionalProperties':False,
            'properties':{'content':{'type':'string','required':True}},
        }

    @staticmethod
    def 任务输出()->dict:
        '任务工具额外带一份给卡片的回执'
        return {
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'content':{'type':'string','required':True},
                'receipt':{'type':'json','required':True},
            },
        }
