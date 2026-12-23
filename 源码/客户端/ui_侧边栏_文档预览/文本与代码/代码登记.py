'代码预览的元数据和正文'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...ui_基础界面组件 import 代码高亮扩展名
from .代码体 import 代码体
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['代码体','登记']

标识='@deepseek-ai/dsh-client-ui-sidebar-documentpreview/code'

def 登记(上下文:上下文,配置:object=None):
    '登记元数据和对应的文档正文'
    def 标题()->str:
        '实现名。是代码'
        return '代码'
    def 登记元数据()->object:
        '后缀跟代码高亮表'
        return 上下文.documentPreviews.登记({
            'id':标识,
            'extensions':代码高亮扩展名,
            'priority':'builtin',
            'title':标题,
            'loading':'text-pages',
            'wrap':True,
        })
    上下文.副作用(登记元数据)
    def 登记正文()->object:
        '挂上代码正文'
        def 登记()->object:
            '登记代码体'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document',
                'key':标识,
            },代码体)
        return 上下文.slots.inject('sidebar.right.tab.document',登记)
    上下文.副作用(登记正文)
