'''连接器页签：官方连接器一行一台，下面是自定义 MCP 服务器的列表。

服务器表单与导入对话框是子组件，各自占一个坑；本页只管列表与两处入口。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,h3,li,p,span,ul

lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import 插件画稿默认

lazy from .控制 import 连接器变了
lazy from .目录 import 官方连接器清单
lazy from .表单页 import 服务器表单
lazy from .导入对话框 import 导入对话框
lazy from .样式_连接器 import 样式模块,所有样式
if 仅类型检查:
    from .控制 import 连接器控制,服务器条目
    from .目录 import 目录条目

__all__=['连接器页']

状态文案={'missing':'未安装','installed':'已安装','enabled':'已启用'}


class 连接器页(组件):
    '插件页上的连接器页签'
    __样式表__=所有样式
    必需份额=('控制器',)
    __监听事件__=(连接器变了,)#快照换了就整棵重画

    def __init__(自身,属性:dict):
        '只记本地的开合：表单在看哪一台、导入对话框开着没有'
        super().__init__(属性)
        自身.导入开着=False
        自身.表单开着=False
        自身.编辑名=None

    def 子组件(自身)->tuple:
        '表单与导入对话框各占一个坑，标识带上它们在看什么'
        控制=自身.属性['控制器']
        声明=[]
        if 自身.表单开着:
            声明.append(('表单'+(自身.编辑名 or '新'),服务器表单,{
                '控制器':控制,
                '名称':自身.编辑名 or '',
                '关闭':自身.关表单,
            }))
        if 自身.导入开着:
            声明.append(('导入',导入对话框,{
                '控制器':控制,
                '关闭':自身.关导入,
            }))
        return tuple(声明)

    def 渲染(自身)->object:
        '官方连接器与自定义服务器两节，末尾接子组件的坑'
        控制=自身.属性['控制器']
        快照=控制.读快照()
        状态=快照['状态']
        if 状态!='ready':
            说明='正在读取连接器状态…' if 状态=='idle' else 快照['失败']
            return div({'class':'页','data-dsh-css':样式模块},
                p({'class':'提示','data-dsh-css':样式模块,'role':'alert' if 状态=='error' else 'status'},
                    说明,
                    button({
                        'type':'button','class':'动作','data-dsh-css':样式模块,
                        '被点击时':自身.点重试(控制),
                    },'重试')))
        子=[]
        if 快照['失败'] is not None:
            子.append(p({'class':'提示','data-dsh-css':样式模块,'role':'alert'},快照['失败']))
        子.append(自身.官方区(控制,快照))
        子.append(自身.服务器区(控制,快照))
        表单坑=自身.取坑('表单'+(自身.编辑名 or '新'))
        if 表单坑 is not None:
            子.append(表单坑)
        导入坑=自身.取坑('导入')
        if 导入坑 is not None:
            子.append(导入坑)
        return div({'class':'页','data-dsh-css':样式模块},*子)

    ################################ 官方连接器 ################################

    def 官方区(自身,控制:连接器控制,快照:dict)->object:
        '官方连接器：一台一行，名称、状态与一颗安装或启停钮'
        行=[自身.官方行(控制,快照,条目) for 条目 in 官方连接器清单]
        return div({'class':'节','data-dsh-css':样式模块},
            div({'class':'节头','data-dsh-css':样式模块},
                h3({'class':'标题','data-dsh-css':样式模块},'官方连接器')),
            ul({'class':'列表','data-dsh-css':样式模块},*行),
        )

    def 官方行(自身,控制:连接器控制,快照:dict,条目:目录条目)->object:
        '一行官方连接器。没有客户端版本时不给安装钮'
        状态=快照['官方'].get(条目.包名,'missing')
        末端=[]
        if 状态=='missing':
            if 快照['版本'] is not None:
                末端.append(button({
                    'type':'button','class':'动作','data-dsh-css':样式模块,
                    '被点击时':自身.点安装(控制,条目,快照['版本']),
                },'安装'))
        else:
            末端.append(button({
                'type':'button','class':'动作','data-dsh-css':样式模块,
                'disabled':快照['忙碌'],
                '被点击时':自身.点切换(控制,条目.包名,状态!='enabled'),
            },'停用' if 状态=='enabled' else '启用'))
        if 状态!='missing' and 快照['可导航']:
            末端.append(button({
                'type':'button','class':'动作','data-dsh-css':样式模块,
                '被点击时':自身.点打开(控制,条目.包名),
            },'打开'))
        return li({'class':'行','data-dsh-css':样式模块},
            span({'class':'图标','data-dsh-css':样式模块,'aria-hidden':'true'},插件画稿默认(28)),
            div({'class':'行主','data-dsh-css':样式模块},
                span({'class':'名','data-dsh-css':样式模块},条目.标题),
                span({'class':'述','data-dsh-css':样式模块},条目.简介),
            ),
            span({'class':'标签','data-dsh-css':样式模块},状态文案[状态]),
            div({'class':'动作行','data-dsh-css':样式模块},*末端),
        )

    def 点安装(自身,控制:连接器控制,条目:目录条目,版本:str)->可调用:
        '装一个连接器。插件页给了安装对话框就交给它，否则直接装'
        def 被点击(_事件:object=None):
            '按当前版本安装'
            安装=自身.属性.get('install')
            if callable(安装):
                安装({'spec':条目.包名+'@'+版本,'title':条目.标题,'version':版本})
                return
            控制.安装官方(条目.标识)
        return 被点击

    def 点切换(自身,控制:连接器控制,包名:str,启用:bool)->可调用:
        '启停一个官方连接器的组合包'
        def 被点击(_事件:object=None):
            '写这个组合包的启停'
            控制.切换官方(包名,启用)
        return 被点击

    def 点打开(自身,控制:连接器控制,包名:str)->可调用:
        '跳到插件页上这个组合包的详情。插件页只给了 openPackage 时就用它'
        def 被点击(_事件:object=None):
            '交给插件页导航'
            打开=自身.属性.get('openPackage')
            if callable(打开):
                打开(包名)
                return
            控制.打开组合包(包名)
        return 被点击

    ################################ 自定义服务器 ################################

    def 服务器区(自身,控制:连接器控制,快照:dict)->object:
        '自定义服务器列表，连同添加与导入两颗钮'
        动作=[]
        if 快照['可用']:
            动作.append(button({
                'type':'button','class':'动作','data-dsh-css':样式模块,
                '被点击时':自身.点添加,
            },'添加 MCP 服务器'))
            动作.append(button({
                'type':'button','class':'动作','data-dsh-css':样式模块,
                '被点击时':自身.点开导入,
            },'导入 MCP 服务器'))
        头=div({'class':'节头','data-dsh-css':样式模块},
            h3({'class':'标题','data-dsh-css':样式模块},'自定义 MCP 服务器'),
            div({'class':'动作行','data-dsh-css':样式模块},*动作))
        if not 快照['可用']:
            return div({'class':'节','data-dsh-css':样式模块},头,
                p({'class':'空句','data-dsh-css':样式模块},'这份部署没有 mcp 管理器行，暂不能管理自定义服务器。'))
        行=[自身.服务器行(控制,项) for 项 in 快照['服务器']]
        子=[头]
        if len(行)==0:
            子.append(p({'class':'空句','data-dsh-css':样式模块},'还没有自定义服务器。'))
        else:
            子.append(ul({'class':'列表','data-dsh-css':样式模块},*行))
        return div({'class':'节','data-dsh-css':样式模块},*子)

    def 服务器行(自身,控制:连接器控制,项:服务器条目)->object:
        '一台服务器：名称、地址、没启动起来的原因、设置与开关'
        可编辑=项.可编辑()
        主=[
            span({'class':'名','data-dsh-css':样式模块},项.名称),
            span({'class':'述','data-dsh-css':样式模块},项.摘要() if 可编辑 else '无法识别的条目'),
        ]
        if 项.状态=='failed':
            主.append(span({'class':'错','data-dsh-css':样式模块},'启动失败：'+项.错误))
        设置属性={
            'type':'button','class':'动作','data-dsh-css':样式模块,
            '被点击时':自身.点设置(项),
        }
        开关属性={
            'type':'button','class':'动作','data-dsh-css':样式模块,
            '被点击时':自身.点设启用(控制,项.名称,项.状态=='disabled'),
        }
        if not 可编辑:
            设置属性['disabled']=True
            开关属性['disabled']=True
        return li({'class':'行','data-dsh-css':样式模块},
            div({'class':'行主','data-dsh-css':样式模块},*主),
            div({'class':'动作行','data-dsh-css':样式模块},
                button(设置属性,'设置'),
                button(开关属性,'开启' if 项.状态=='disabled' else '关闭'),
            ),
        )

    def 点添加(自身,_事件:object=None):
        '新服务器的空表单'
        自身.编辑名=None
        自身.表单开着=True
        自身.刷新()

    def 点重试(自身,控制:连接器控制)->可调用:
        '读失败之后的重试。重读在别的线程里跑'
        def 被点击(_事件:object=None):
            '再读一次宿主'
            控制.后台(控制.刷新)
        return 被点击

    def 点设置(自身,项:服务器条目)->可调用:
        '一台服务器的表单'
        def 被点击(_事件:object=None):
            '打开这一台的表单'
            自身.编辑名=项.名称
            自身.表单开着=True
            自身.刷新()
        return 被点击

    def 点设启用(自身,控制:连接器控制,名称:str,启用:bool)->可调用:
        '一台服务器的开关'
        def 被点击(_事件:object=None):
            '写这一台的启停'
            控制.设启用(名称,启用)
        return 被点击

    def 点开导入(自身,_事件:object=None):
        '打开导入对话框，并让数据层立刻扫一次'
        自身.导入开着=True
        自身.属性['控制器'].扫描导入()
        自身.刷新()

    def 关导入(自身):
        '收起导入对话框，数据层也回到关闭'
        自身.导入开着=False
        自身.属性['控制器'].关闭导入()
        自身.刷新()

    def 关表单(自身):
        '收起表单，回到列表'
        自身.表单开着=False
        自身.编辑名=None
        自身.刷新()
