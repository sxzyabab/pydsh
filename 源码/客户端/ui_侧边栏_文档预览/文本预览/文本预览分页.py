'文本标签的分页、内容编组和导航应答'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..状态.存储 import 文档签状态

__all__=['文本预览分页']

class 文本预览分页:
    '文本标签的分页与内容编组'

    def 读下一页(自身,能读:bool,当前:文档签状态|None,文件:dict,签:dict,载到:int,观察版本:object):
        '文本模式还没到文件尾时读下一页'
        if not 能读 or 当前 is None or 当前.加载中 or 当前.到尾:
            return
        自身.属性['loadPage'](签['id'],文件,载到+1,观察版本)

    def 编内容(自身,模式:object,当前:文档签状态|None,已载:list,签:dict)->dict|None:
        '交给文档槽的内容。渲染器模式带上这一修订的完成和失败'
        if 模式=='renderer':
            if 当前 is None:
                return None
            return {
                'kind':'renderer',
                'revision':当前.加载修订,
                'reload':自身.绑定渲染器重载(签),
                'failed':自身.绑定渲染器失败(签,当前),
                'loaded':自身.绑定渲染器载好(签,当前),
            }
        if 模式=='bytes-complete':
            if 当前 is None or 当前.完整 is None:
                return None
            return {'kind':'bytes','data':当前.完整['data']}
        if 当前 is None or len(已载)==0:
            return None
        段=[]
        for 页 in 已载:
            if 页.行数>0:
                段.append(页.文本)
        return {'kind':'text','pages':已载,'text':'\n'.join(段),'eof':当前.到尾}

    def 绑定渲染器重载(自身,签:dict)->可调用:
        '作废当前修订并让渲染器再加载'
        属性=自身.属性
        元=属性['资源'].取源(签['contentId']).读快照()
        元值=元.get('value')
        观察版本=元值.get('version') if 元值 is not None else None

        def 重载():
            '按当前实现的标识再准备一次'
            属性['prepareRenderer'](签['id'],签['contentId'],观察版本,True)

        return 重载

    def 绑定渲染器失败(自身,签:dict,当前:文档签状态)->可调用:
        '这一修订加载失败'
        存储=自身.属性['存储']
        修订=当前.加载修订

        def 失败():
            '记下这一修订失败'
            存储.渲染器失败(签['id'],修订)

        return 失败

    def 绑定渲染器载好(自身,签:dict,当前:文档签状态)->可调用:
        '这一修订显示的源版本'
        存储=自身.属性['存储']
        修订=当前.加载修订

        def 载好(版本:object):
            '记下渲染器读到的版本'
            存储.已渲染(签['id'],修订,版本)

        return 载好
