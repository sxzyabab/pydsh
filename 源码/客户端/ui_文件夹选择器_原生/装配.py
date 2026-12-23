'无渲染原生目录流：两个 directory-flow 洞各登记一份占用者'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .异常 import 文件夹选择器原生错误
from . import 流
from ..ui_入口 import 发起页
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['流','文件夹选择器原生插件']

def 取页()->object:
    '这条调用发起的页的窗口。还没挂上就抛'
    页面=发起页()
    if 页面 is None:
        raise 文件夹选择器原生错误('选择目录的调用没有发起的页面')
    return 页面.窗口


class 文件夹选择器原生插件:
    '桌面桥在就用它的 pick，否则用宿主的 pickDirectory。两个 directory-flow 洞声明齐了，再同一笔事务各登记一份占用者'
    依赖=['slots','uiWorkspace']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 挑选()->object:
            '桌面桥在就用它，否则打开宿主的单目录选择器'
            桌面=取页()['__DSH_DIRECTORY_PICKER__']
            if 桌面 == None:#属性不存在。桥值可能是 undefined
                return 上下文.uiWorkspace.pickDirectory()
            return 桌面.pick()
        def 注入面(*位置参数:object)->dict:
            '两个洞共用。只有 pick'
            return {'pick':挑选}
        def 等侧栏()->object:
            '英雄洞出现之后再等侧栏洞。两边都在才安装这一对'
            def 两侧登记():
                '两次登记是一笔事务，任一失败就整笔撤回'
                英雄占用=流.原生目录流()#英雄洞一份状态
                侧栏占用=流.原生目录流()#侧栏洞一份状态
                拆英雄=上下文.slots.register({'name':'conversation.hero.workspace.directoryFlow','inject':注入面},英雄占用)
                拆侧栏=上下文.slots.register({'name':'sidebar.workspaces.directoryFlow','inject':注入面},侧栏占用)
                def 卸英雄():
                    '登记撤下时丢掉还在飞的结算，并卸掉登记'
                    英雄占用.卸下()
                    拆英雄()
                def 卸侧栏():
                    '登记撤下时丢掉还在飞的结算，并卸掉登记'
                    侧栏占用.卸下()
                    拆侧栏()
                yield 卸英雄
                yield 卸侧栏
            return 上下文.slots.inject('sidebar.workspaces.directoryFlow',两侧登记)
        上下文.slots.inject('conversation.hero.workspace.directoryFlow',等侧栏)

default=文件夹选择器原生插件
