'收起的会话视图、能到达时的插件发现，以及创造草稿'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import (
    具名图标,
    描边图标集,
    菜单样式表,
    组件,
)
lazy from .样式_入口菜单 import 样式模块,所有样式 as 入口菜单样式表

__all__=['入口菜单内容','样式模块','所有样式','导航在场变了']

所有样式=(*入口菜单样式表,*菜单样式表)

导航在场变了='entry-customization/changed'#装配 设在场 广播


class 入口菜单内容(组件):
    '先画收起的会话视图，再画发现和创造。不提供固定或排序'
    __样式表__=所有样式
    __监听事件__=(导航在场变了,)

    def 渲染(自身)->object:
        '按这一轮的入口列整批刷新。菜单内容不占布局'
        可浏览=自身.可浏览()
        入口列=自身.入口列()
        子=[]
        for 条目 in 入口列:
            字='' if 条目.get('label') is None else str(条目['label'])
            名子=[span({
                'class':'entryTitle',
                'data-dsh-css':样式模块,
            },字)]
            if 条目.get('active') is True:
                名子.append(span({
                    'class':'activeMark',
                    'data-dsh-css':样式模块,
                },描边图标集.勾描边({'size':16})))
            行属性={
                'type':'button',
                'role':'menuitem',
                'class':'菜单项',
                '被点击时':自身.绑点入口(条目.get('id')),
            }
            if 条目.get('active') is True:
                行属性['aria-current']='page'
            子.append(button(行属性,span({
                'class':'entryName',
                'data-dsh-css':样式模块,
            },*名子)))
        if 可浏览 and len(入口列)>0:
            子.append(div({'class':'菜单隔','role':'separator'}))
        if 可浏览:
            子.append(button({
                'type':'button',
                'role':'menuitem',
                'class':'菜单项',
                '被点击时':自身.点击_浏览按钮,
            },
                具名图标.Cordis插件14({'size':16}),
                span({},'浏览更多插件'),
            ))
        if 可浏览 is not True and len(入口列)>0:
            子.append(div({'class':'菜单隔','role':'separator'}))
        子.append(button({
            'type':'button',
            'role':'menuitem',
            'class':'菜单项',
            '被点击时':自身.点击_创造按钮,
        },
            具名图标.加号16({'size':16}),
            span({},'创建你的插件'),
        ))
        return div({'style':'display:contents'},*子)

    def 可浏览(自身)->bool:
        '导航服务是否在场'
        return 自身.属性['导航在场']['值'] is True

    def 入口列(自身)->list:
        '会话区域才列出收起的视图'
        if 自身.属性.get('region')!='conversation':
            return []
        列=自身.属性.get('entries')
        return [] if 列 is None else 列

    def 绑点入口(自身,标识:object)->可调用:
        '先关上菜单，再打开这个视图'

        def 点击_入口项(事件:object=None):
            '关菜单并切到这一视图'
            if 自身.属性.get('onDismiss') is not None:
                自身.属性['onDismiss']()
            if 自身.属性.get('onOpen') is not None:
                自身.属性['onOpen'](标识)

        return 点击_入口项

    def 点击_浏览按钮(自身,事件:object=None):
        '先关上菜单，再打开插件列表'
        if 自身.属性.get('onDismiss') is not None:
            自身.属性['onDismiss']()
        if 自身.属性.get('browsePlugins') is not None:
            自身.属性['browsePlugins']()

    def 点击_创造按钮(自身,事件:object=None):
        '先关上菜单，再准备创造草稿'
        if 自身.属性.get('onDismiss') is not None:
            自身.属性['onDismiss']()
        if 自身.属性.get('createPlugin') is not None:
            自身.属性['createPlugin']()
