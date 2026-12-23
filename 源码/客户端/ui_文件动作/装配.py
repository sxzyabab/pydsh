'跟菜单和图片组件无关的原始文件动作'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ..ui_基础界面组件 import 描边图标集,具名图标
from .文件 import 浏览器文件动作
from .菜单 import 登记文件菜单,图标另存描边
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['文件动作界面插件','浏览器文件动作']


class 文件动作界面插件:
    '提供 fileActions。菜单要等右键菜单和远程文件服务'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        动作=浏览器文件动作(None)
        from ..ui_渲染器 import 挂载工具
        挂载工具.挂接上页面(上下文,动作.接上页面,'ui-file-actions: 页面钩子')
        上下文.提供服务('fileActions',动作)

        def 寿命()->object:
            '卸下时放掉下载用的对象地址'
            return 动作.拆除

        上下文.副作用(寿命,'file actions: lifetime')

        def 装上(子:上下文):
            '图标和两种菜单一起挂'

            def 图标():
                '三个动作的图标'
                yield 子.slots.register(
                    {'name':'contextMenu.icon','key':'file-actions.copy'},
                    描边图标集.复制描边)
                yield 子.slots.register(
                    {'name':'contextMenu.icon','key':'file-actions.download'},
                    具名图标.下载16)
                yield 子.slots.register(
                    {'name':'contextMenu.icon','key':'file-actions.save'},
                    图标另存描边)

            子.slots.inject('contextMenu.icon',图标)
            登记文件菜单(子,动作)

        上下文.inject(
            ['contextMenus','slots','workspaceFiles','sessions',
             'sessionPersistence','sandboxPolicy','sessionController'],
            装上,
        )

default=文件动作界面插件
