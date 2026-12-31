from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .标记文本体 import 标记文本体,标记文本面板,新建标记文本面板,所有样式
lazy from . import (
    前置元数据,
    标记文本体,
    路径图片,
    样式_标记文本体,
)
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['标记文本体标识','标记文本定义','登记','标记文本体','标记文本面板','新建标记文本面板','所有样式','样式_标记文本体']
标记文本体标识='@deepseek-ai/dsh-client-ui-sidebar-documentpreview/markdown'#实现 id


def 标记文本定义(标题:可调用)->dict:
    '描述 Markdown 实现而不接管加载'
    return {
        'id':标记文本体标识,
        'extensions':['md','markdown'],
        'priority':'builtin',
        'title':标题,
        'loading':'text-pages',
        'wrap':False,
    }


def 登记(上下文:上下文,配置:object=None):
    '登记元数据与文档正文'

    def 标题()->str:
        '实现名。是 Markdown'
        return 'Markdown'
    def 登记元数据()->object:
        '挂 Markdown 元数据'
        return 上下文.documentPreviews.register(标记文本定义(标题))

    上下文.副作用(登记元数据,'document-markdown: metadata')

    def 挂正文()->object:
        '正文进文档子槽'

        def 登记正文()->object:
            '登记 Markdown 正文'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document',
                'key':标记文本体标识,
            },标记文本面板)

        return 上下文.slots.inject('sidebar.right.tab.document',登记正文)

    上下文.副作用(挂正文,'document-markdown: body')
