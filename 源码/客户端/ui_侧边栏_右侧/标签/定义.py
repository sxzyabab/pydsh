'向导类型的第一段登记：它是什么'
from __future__ import annotations
lazy from ..约定.种子 import 向导种类

__all__=['向导标识','向导定义']

向导标识='@deepseek-ai/dsh-client-ui-sidebar-right/guide'


def 向导定义()->dict:
    '内建向导'
    def 标题(地址:str|None=None)->str:
        '标签页上的字'
        return '开始'

    return {
        'id':向导标识,
        'kind':向导种类,
        'priority':'builtin',
        'title':标题,
    }
