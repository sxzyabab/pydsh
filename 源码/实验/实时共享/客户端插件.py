'浏览器入口。有查看者全局就挂查看页，否则挂分享操作'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..liveshare协议 import 查看者全局名
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['实时共享界面插件','设置管理分享打开器']

打开器=None


def 是查看页(页面:object)->bool:
    '载体写过全局才是查看页'
    return getattr(页面.窗口,查看者全局名,None) is not None

def 设置管理分享打开器(打开:可调用|None):
    '绑上工作区的打开动作。这一页没有就传 None'
    global 打开器
    打开器=打开


class 实时共享界面插件:
    '来源座位两边都挂。管理远程只在所有者页'
    依赖=['slots','liveshareShares']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 注入来源()->object:
            from .查看者.ui_用户来源 import 共享会话来源,分享查看者作者
            def 选择(所有者:object)->object:
                if not isinstance(所有者,dict) or 所有者.get('kind')!='user':
                    return None
                return 分享查看者作者(所有者.get('source'))
            return 上下文.slots.register({
                'name':'conversation.chat.user.before',
                'select':选择,
            },共享会话来源)
        上下文.slots.inject('conversation.chat.user.before',注入来源)

        页面角色已定=[None]#部署常量，仅第一页

        def 挂查看页或操作(页面:object):
            '页面建好后才分得清查看页和所有者页。槽登记是进程级的，只挂一次'
            if 页面角色已定[0] is not None:
                return
            查看页=是查看页(页面)
            页面角色已定[0]='查看' if 查看页 else '所有者'
            if 查看页:
                from .查看者 import 查看者会话插件
                上下文.注册表.启动插件(查看者会话插件)
                from .查看者 import 查看者品牌插件,查看者模型插件,查看者权限插件,查看者分享路径插件,查看者会话行插件
                上下文.注册表.启动插件(查看者品牌插件)
                上下文.注册表.启动插件(查看者模型插件)
                上下文.注册表.启动插件(查看者权限插件)
                上下文.注册表.启动插件(查看者会话行插件)
                上下文.注册表.启动插件(查看者分享路径插件)
                return
            挂所有者页(上下文)
        from ...客户端.ui_渲染器 import 挂载工具
        挂载工具.挂接上页面(上下文,挂查看页或操作,'liveshare: 页面钩子')

default=实时共享界面插件


def 挂所有者页(上下文:上下文):
    '来源座位和页眉的分享按钮'
    from .所有者.所有者展示 import 忘记所有者展示,记住所有者身份
    工作区=上下文.get('uiWorkspace')
    if 工作区 is None:
        上下文.日志.警告('缺 uiWorkspace，管理分享打开未注册')
    else:
        def 打开管理会话(会话标识:object):
            '管理器选中的会话交给工作区打开'
            工作区.openSession(会话标识)
        def 解开打开器():
            '面卸下时解开导航'
            设置管理分享打开器(None)
        def 登记打开器()->可调用:
            '把管理器的打开动作交给工作区'
            设置管理分享打开器(打开管理会话)
            return 解开打开器
        上下文.副作用(登记打开器)
    def 挂操作(范围:上下文):
        分享=范围.liveshareShares
        记住所有者身份(分享)
        def 登记遗忘()->可调用:
            '面卸下时忘掉所有者显示名'
            return 忘记所有者展示
        上下文.副作用(登记遗忘)
        def 注入(*位置参数:object)->dict:
            return {'shares':分享}
        def 登记()->object:
            from .所有者.ui_分享动作 import 分享动作
            return 范围.slots.register({
                'name':'conversation.session.header.utilities',
                'id':'liveshare-share',
                'order':30,
                'inject':注入,
            },分享动作)
        范围.slots.inject('conversation.session.header.utilities',登记)
    上下文.依赖启动(['liveshareShares'],挂操作)
