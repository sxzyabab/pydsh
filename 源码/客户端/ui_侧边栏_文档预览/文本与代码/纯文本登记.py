'纯文本实现，走和别的查看器同一套文档扩展点'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .文本体 import 文本体
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['纯文本体标识','登记']

纯文本体标识='@deepseek-ai/dsh-client-ui-sidebar-documentpreview/text'

def 登记(上下文:上下文,配置:object=None):
    '登记纯文本回落的元数据和带键正文'
    def 标题()->str:
        '实现名。是纯文本'
        return '纯文本'
    def 登记元数据()->object:
        '登记空后缀的 builtin 回落'
        return 上下文.documentPreviews.登记({
            'id':纯文本体标识,
            'extensions':[],
            'priority':'builtin',
            'title':标题,
            'loading':'text-pages',
            'wrap':True,
        })
    上下文.副作用(登记元数据)
    def 登记正文()->object:
        '挂上 sidebar.right.tab.document 的纯文本键'
        def 登记()->object:
            '登记文本体'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document',
                'key':纯文本体标识,
            },文本体)
        return 上下文.slots.inject('sidebar.right.tab.document',登记)
    上下文.副作用(登记正文)
