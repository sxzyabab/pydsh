from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .表格正文 import 表格正文
lazy from . import (
    xls,
    xlsx,
    xlsx归档,
    分隔文本,
    工作者,
    格式,
    模型,
    表格正文,
    语法解析,
    转换,
)
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..配置 import 表格上限

__all__=['登记']

实现键='@deepseek-ai/dsh-client-ui-sidebar-documentpreview/excel'

def 登记(上下文:上下文,上限:表格上限):
    '登记浏览器表格预览及其寿命所属槽'
    def 标题()->str:
        '实现名。是表格'
        return '表格'
    def 登记类型()->object:
        return 上下文.documentPreviews.register({
            'id':实现键,
            'extensions':['xlsx','xls','csv','tsv'],
            'binaryExtensions':['xlsx','xls'],
            'priority':'builtin',
            'title':标题,
            'loading':'bytes-complete',
            'wrap':False,
        })
    上下文.副作用(登记类型)
    def 挂正文()->object:
        def 登记正文()->object:
            def 注入(*位置参数:object)->dict:
                '把解析上限交给表格正文'
                return {'limits':上限}
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document',
                'key':实现键,
                'inject':注入,
            },表格正文)
        return 上下文.slots.inject('sidebar.right.tab.document',登记正文)
    上下文.副作用(挂正文)
