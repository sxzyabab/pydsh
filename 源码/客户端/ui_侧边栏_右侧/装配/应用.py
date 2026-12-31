'右侧栏根装配：登记表、导航、席位、快捷键和焦点'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...ui_渲染器 import 挂载工具
lazy from ...ui_入口 import 发起页,页面拆除时执行
lazy from ...ui_布局 import 布局变了
lazy from pywebbridge.异常 import 桥接服务异常
lazy from ..异常 import 右侧侧栏错误
lazy from ..标签.标签注册表 import 右侧侧栏标签注册表
lazy from ..标签.定义 import 向导标识,向导定义
lazy from ..标签.向导体 import 向导体
lazy from ..标签.向导标题 import 向导标题
lazy from ..视图.会话视图集 import 侧栏会话视图集
lazy from ..视图.焦点 import 观察侧栏焦点
lazy from ..视图.快捷键 import 登记右侧侧栏快捷键
lazy from ..状态.存储 import 右侧侧栏存储
lazy from ..装配.服务 import 创建右侧侧栏控制器
lazy from ..壳.关闭焦点 import 打开并聚焦窗格,关闭并聚焦窗格
lazy from ..壳.右侧侧栏 import 右栏席
lazy from ..壳.右栏根 import 右栏根
lazy from ..壳.侧栏面板 import 呈现值
lazy from ..壳.展开按钮 import 展开按钮
lazy from ..约定.槽位 import (
    席名右栏,
    席名右栏会话,
    席名右侧签正文,
    席名右侧签标题,
    席名右侧向导,
    席名右侧向导条目,
    席名右侧签菜单项,
    席名头部角,
)
lazy from ..约定.种子 import 默认种子
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ...ui_入口 import 页面
    from ...ui_布局 import 布局控制器
    from ..装配.服务 import 右侧侧栏控制器
    from ..壳.侧栏面板 import 右栏呈现

__all__=['侧边栏右侧界面插件']


class 侧边栏右侧界面插件:
    '提供登记表和导航，挂右栏、展开钮和向导'
    依赖=['slots','layout','resources','sessions','uiSession','shortcuts']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #标签表和视图集供本插件的副作用共用
        上下文=自身.上下文
        标签表=右侧侧栏标签注册表(上下文)
        视图集=侧栏会话视图集(上下文,上下文.sessions)

        def 订布局(监听:可调用)->object:
            '主面板与列宽变了就通知。广播不带载荷，监听直接收'
            return 上下文.监听(布局变了,监听)

        #视图集合的生命周期跟这条副作用走
        def 装视图()->可调用:
            '跟当前主视图选择，后台视图继续留着'

            def 同步():
                '选择现在这份会话'
                视图集.选择(上下文.uiSession.读主视图标识())

            退订=上下文.监听('ui-session/main-view-changed',同步)
            同步()

            def 拆除():
                '退订并放掉全部视图'
                退订()
                视图集.拆除()

            return 拆除

        上下文.副作用(装视图,'ui-sidebar-right: retained Session views')
        #读全屏、开关窗格和钉资源都收进控制器
        布局:布局控制器=上下文.layout#布局服务
        自动全屏=[False]

        def 读自动全屏()->bool:
            '席最后一次报上来的窄视口规则'
            return 自动全屏[0]

        def 打开聚焦(会话标识:str,打开:可调用):
            '提交打开后再聚焦窗格'
            页:页面|None=发起页()#发起这一次调用的页
            if 页 is None:
                raise 右侧侧栏错误('打开窗格的调用没有发起的页面')
            打开并聚焦窗格(页.窗口.document,会话标识,打开)

        def 关闭聚焦(会话标识:str,窗格标识:str,关闭:可调用):
            '提交关闭后再聚焦还在的窗'
            页:页面|None=发起页()#发起这一次调用的页
            if 页 is None:
                raise 右侧侧栏错误('关闭窗格的调用没有发起的页面')
            关闭并聚焦窗格(页.窗口.document,会话标识,窗格标识,关闭)

        def 钉住(地址:str,结束登记:可调用):
            '出现次活着就钉住资源，结束时按这份登记放开'
            上下文.resources.钉住(地址,结束登记)

        双件=创建右侧侧栏控制器(上下文,标签表,钉住,{
            'autoFullscreen':读自动全屏,
            'openWithFocus':打开聚焦,
            'closeWithFocus':关闭聚焦,
        })
        控制器:右侧侧栏控制器=双件['controller']#导航控制器
        认领=双件['adopt']
        显示=双件['show']
        测量=双件['measure']

        #在屏订阅跟视图集和布局绑在一起
        def 装在屏()->可调用:
            '主列是对话时，选中的会话就是在屏会话'
            def 同步():
                '面板盖住主列时没有在屏会话'
                选中=None
                for 视图 in 视图集.读():
                    if 视图.get('selected'):
                        选中=视图
                        break
                面板=布局.读活动面板标识()
                主列空=面板 is None
                if 主列空 and 选中 is not None:
                    显示(选中.get('sessionId'))
                else:
                    显示(None)

            退视图=视图集.订(同步)
            退面板=订布局(同步)
            同步()

            def 拆除():
                '卸掉订阅，并清掉在屏会话'
                退视图()
                退面板()
                显示(None)

            return 拆除

        上下文.副作用(装在屏,'ui-sidebar-right: on-screen Session')
        #标签表与控制器发布给别的插件
        拆登记=上下文.反射.提供服务('sidebarRightTabs',标签表)
        拆服务=上下文.反射.提供服务('sidebarRight',控制器)

        def 装服务面()->可调用:
            '席都卸了之后再拆这两张脸'
            def 拆除():
                '结束出现次，再撤服务'
                控制器.标签域.拆除()
                拆服务()
                拆登记()

            return 拆除

        上下文.副作用(装服务面,'ui-sidebar-right: service faces')

        #右栏快捷键在控制器就绪后登记
        def 装快捷键()->可调用:
            '命令对着发起的页面'
            def 关窗口():
                '关窗口失败只记到控制台'
                try:
                    上下文.shortcuts.closeWindow()
                except Exception as 错误:
                    上下文.日志.错误('关闭窗口失败',错误)

            return 登记右侧侧栏快捷键(上下文.shortcuts,控制器,关窗口)

        上下文.副作用(装快捷键,'ui-sidebar-right: shortcuts')

        #每页连接各自观察文档焦点
        def 装焦点()->可调用:
            拆焦点={}
            def 页面到了(页面:页面):
                '换到这一页的文档。上一页的观察挂在它自己的连接上，换页时不能再调它的拆除'
                拆焦点[id(页面)]=观察侧栏焦点(页面.窗口.document)
            挂载工具.挂接上页面(上下文,页面到了,'ui-sidebar-right: 页面焦点钩子')
            def 页面走了(页面:页面):
                '这一页注销：摘掉它的焦点观察'
                拆=拆焦点.pop(id(页面),None)
                if 拆 is None:
                    return
                try:
                    拆()
                except 桥接服务异常:
                    pass#连接已断，观察随连接消失
            def 订离开()->object:
                '注销时清理'
                return 页面拆除时执行(页面走了)
            def 拆除():
                '卸掉全部焦点监听'
                for 拆 in list(拆焦点.values()):
                    拆()
                拆焦点.clear()
            上下文.副作用(订离开,'ui-sidebar-right: 页面焦点寿命')
            return 拆除

        上下文.副作用(装焦点,'ui-sidebar-right: focus')

        #右栏席、展开钮和向导最后挂
        def 挂席与向导()->可调用:
            '一个存储挂两席，再按公开路径登记向导'
            #种子、认领和占位在挂槽之前备好
            def 取种子()->dict:
                '现读默认页'
                return 默认种子(标签表)

            右栏存储=右侧侧栏存储(上下文,取种子)
            认领表={}
            上次呈现=[None]

            def 挂上认领(会话标识:str):
                '第一次见到这个会话时认领它，之后跟着表面走'
                旧=认领表.get(会话标识)
                if 旧 is not None:
                    旧()
                认领表[会话标识]=认领(会话标识,右栏存储)

            def 同步呈现(呈现:右栏呈现):
                '告诉框架这一栏现在怎么占位。与上次相同就不写，写入会同步通知'
                键=(呈现.显示,呈现.轨道,呈现.全屏)
                if 键==上次呈现[0]:
                    return
                上次呈现[0]=键
                if 呈现.显示:
                    布局.报告右栏呈现(呈现.轨道 is True,呈现.全屏 is True)
                else:
                    布局.报告右栏藏起()

            def 在屏呈现(*_位置:object):
                '在屏会话的右栏呈现。由视图、面板与表面存储变化驱动，不参与渲染'
                选中=None
                for 视图 in 视图集.读():
                    if 视图.get('selected'):
                        选中=视图
                        break
                面板=布局.读活动面板标识()
                主列空=面板 is None
                活动=主列空 and 选中 is not None
                表面=None
                if 选中 is not None:
                    会话标识=选中.get('sessionId')
                    表面=右栏存储.读快照().按会话.get(会话标识)
                同步呈现(呈现值(活动,表面,自动全屏[0]))

            #三条订阅一起推第一次占位
            退视图呈现=视图集.订(在屏呈现)
            退面板呈现=订布局(在屏呈现)
            退存储呈现=右栏存储.订(在屏呈现)
            在屏呈现()

            #分栏、全屏和开标签从席位打回控制器
            def 报自动全屏(值:bool):
                '窄视口规则，给全屏命令读'
                自动全屏[0]=值

            def 分栏(窗格标识:str):
                '和快捷键同一条路'
                控制器.分栏(窗格标识)

            def 切换全屏():
                '有目标才切换'
                目标=控制器.命令目标()
                if 目标 is not None:
                    控制器.切换全屏(目标)

            def 开标签(种类:str,选项:dict|None=None):
                '加号走公开的打开'
                控制器.打开标签(种类,选项)

            注入={
                'syncPresentation':同步呈现,
                'reportAutoFullscreen':报自动全屏,
                'splitPane':分栏,
                'toggleFullscreen':切换全屏,
                'openTab':开标签,
                '快捷键':上下文.shortcuts,
                '标签表':标签表,
                '右栏存储':右栏存储,
            }
            拆除类型=[标签表.登记(向导定义())]

            #席位注入在存储和控制器就绪之后
            def 挂上视图(引用:object)->可调用:
                '把这一份视图挂进右栏'
                return 视图集.挂载(引用)

            def 根注入(*位置参数:object)->dict:
                '右栏根要视图服务、布局服务与视图挂载。注入会带上键'
                return {
                    '视图集':视图集,
                    '布局':布局,
                    'mountView':挂上视图,
                }

            def 挂右栏():
                '根席和会话席'
                yield 上下文.slots.register({
                    'name':席名右栏,
                    'children':{席名右栏会话:{'kind':'single','scope':'session'}},
                    'inject':根注入,
                },右栏根)

                def 会话注入(会话标识:str,*位置参数:object)->dict:
                    '这一会话的关闭、测量和出现次'
                    挂上认领(会话标识)

                    def 量(能分:object):
                        '宽度够不够分栏'
                        测量(会话标识,能分)

                    def 关签(标签标识:str):
                        '清理失败只记到控制台，签留着'
                        try:
                            控制器.在会话关闭(会话标识,标签标识)
                        except Exception as 错误:
                            上下文.日志.错误('关闭侧栏标签失败：',错误)

                    def 出现(签:dict)->dict:
                        '已提交的出现次'
                        return 控制器.标签域.出现(会话标识,签)

                    面=dict(注入)
                    面['存储']=右栏存储
                    面['measureRoom']=量
                    面['closeTab']=关签
                    面['标签域']=控制器.标签域
                    面['occurrence']=出现
                    return 面

                yield 上下文.slots.register({
                    'name':席名右栏会话,
                    'children':{
                        席名右侧签正文:{'kind':'keyed','scope':'session'},
                        席名右侧签标题:{'kind':'keyed','scope':'session'},
                        席名右侧签菜单项:{'kind':'list','scope':'session'},
                    },
                    'inject':会话注入,
                },右栏席)

            拆席=上下文.slots.inject(席名右栏,挂右栏)

            #标题角槽位单独注入
            def 展开注入(*位置参数:object)->dict:
                '标题角打开按钮要快捷键服务与这一栏的表面存储'
                return {
                    '快捷键':上下文.shortcuts,
                    '右栏存储':右栏存储,
                    '存储':右栏存储,
                }

            def 挂展开()->可调用:
                '标题角上的打开按钮，用同一份存储'
                return 上下文.slots.register({
                    'name':席名头部角,
                    'inject':展开注入,
                },展开按钮)

            拆展开=上下文.slots.inject(席名头部角,挂展开)
            #向导正文带条目槽和链式子槽
            向导注入={
                '快捷键':上下文.shortcuts,
                '标签表':标签表,
            }

            def 注入向导(*位置参数:object)->dict:
                '向导正文的钩子。注入会带上键'
                return 向导注入

            def 挂向导()->可调用:
                '向导正文'
                return 上下文.slots.register({
                    'name':席名右侧签正文,
                    'key':向导标识,
                    'children':{
                        席名右侧向导条目:{
                            'kind':'keyed','scope':'session',
                        },
                        席名右侧向导:{
                            'kind':'chain','scope':'session',
                        },
                    },
                    'inject':注入向导,
                },向导体)

            拆向导=上下文.slots.inject(席名右侧签正文,挂向导)

            def 挂向导标题()->可调用:
                '向导标签'
                return 上下文.slots.register({
                    'name':席名右侧签标题,
                    'key':向导标识,
                },向导标题)

            拆标题=上下文.slots.inject(席名右侧签标题,挂向导标题)

            def 拆除():
                '先摘标题和向导，再摘席，最后放掉认领与呈现订阅'
                拆标题()
                拆向导()
                拆展开()
                拆席()
                for 拆 in reversed(拆除类型):
                    拆()
                退视图呈现()
                退面板呈现()
                退存储呈现()
                for 释放 in list(认领表.values()):
                    释放()
                认领表.clear()

            return 拆除

        上下文.副作用(挂席与向导,'ui-sidebar-right: seats and shipped tab type')

default=侧边栏右侧界面插件
