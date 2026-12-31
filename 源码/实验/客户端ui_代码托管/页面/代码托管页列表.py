'代码托管页的变更请求卡片列表'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,p
lazy from ..差异视图.变更请求卡片 import 变更请求卡片
lazy from .代码托管页公共 import 样式模块,空标题段

__all__=[]


class 代码托管页列表:
    '按地址复用卡片，空列表和卡片列表互换'
    def 绑切换(自身,网址:object)->可调用:
        '记下这张卡片的展开'
        def 点击_条目(要展开:bool,钉网址:object=网址):
            '写进用户选择再刷新'
            自身.记展开(钉网址,要展开)
            自身.刷新()
        return 点击_条目

    def 列表子组件(自身,条目表:list)->list:
        '每条变更请求一张卡片'
        展开=自身.展开集(条目表)
        项=[]
        for 条目 in 条目表:
            网址=条目.get('url')
            项.append(('卡片:'+str(网址),变更请求卡片,{
                't':自身.属性.get('t'),
                'entry':条目,
                'sessionId':自身.属性.get('sessionId'),
                'expanded':网址 in 展开,
                'openLink':自身.属性.get('openLink'),
                'markReady':自身.属性.get('markReady'),
                'merge':自身.属性.get('merge'),
                'openChanges':自身.属性.get('openChanges'),
                'onToggle':自身.绑切换(网址),
            }))
        return 项

    def 列表描述(自身,条目表:list)->object:
        '空列表给一句说明，有卡片就按顺序取坑'
        if len(条目表)==0:
            return div(
                {'data-dsh-css':样式模块,'class':'empty'},
                空标题段('本会话还没有变更请求'),
                p(
                    {'data-dsh-css':样式模块,'class':'emptyHint'},
                    '本会话关联的变更请求（创建、查看、编辑或检出的，以及所在分支或推送分支上的）会显示在这里',
                ),
            )
        节点=[]
        for 条目 in 条目表:
            块=自身.取坑('卡片:'+str(条目.get('url')))
            if 块 is not None:
                节点.append(块)
        return div({'data-dsh-css':样式模块,'class':'list'},*节点)
