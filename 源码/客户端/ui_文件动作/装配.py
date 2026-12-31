'跟菜单和图片组件无关的原始文件动作'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_基础界面组件 import 描边图标集,具名图标,描边图标工具,常规描边
lazy from .文件 import 浏览器文件动作
lazy from .菜单 import 登记文件菜单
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
                def 图标另存描边(属性:object=None)->object:
                    '另存为的磁盘轮廓'
                    return 描边图标工具.描边图标(属性,'0 0 16 16',[
                        'M3 2.5h7.2L13.5 5.8V13.5H3z',
                        'M5 2.5V6.2H10',
                        'M5 13.5V9.2H11V13.5',
                    ],16,常规描边)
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
