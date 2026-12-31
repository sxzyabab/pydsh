'通用设置插件：配置、设置壳、通用条目分区与桌面更新'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...配置.配置 import 页面策略,易变
lazy from ..ui_基础界面组件 import 模态层
lazy from . import (
    异常,
    壳层,
    常规条目分区,
    开发者工具行,
    当前版本行,
    文档存储,
    文档动作,
    桌面更新,
    桌面更新指示器,
    设置触发器与面板,
    设置根,
    样式_壳层,
    样式_当前版本行,
    样式_文档动作,
    样式_开发者工具行,
    样式_通用分区,
    样式_桌面更新指示器,
    样式_设置根,
)
lazy from .设置触发器与面板 import 壳变了
lazy from .设置根 import 会话列表变了,快捷键变了,槽位变了
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '配置','通用设置界面插件',
    '异常','壳层','常规条目分区','开发者工具行','当前版本行',
    '文档存储','文档动作','桌面更新','桌面更新指示器','设置根',
    '会话列表变了','快捷键变了','槽位变了',
]


class 通用设置配置(BaseModel):
    '通用设置的宿主偏好。welcomeNoticeVersion 运行中可更新'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    欢迎通知版本:Annotated[str|None,易变()]=Field(None,alias='welcomeNoticeVersion',description='已经看过欢迎通知的版本')

@数据类
class 设置壳状态:
    '设置壳的一份快照。打开着，最多选中一个分区'
    打开:bool=False
    活动分区标识:object=None


class 设置壳存储:
    '设置壳的开关与选中分区。组件只读快照，写入走这里'
    def __init__(自身,上下文:上下文):
        '默认关着，没有选中分区'
        自身.上下文=上下文
        自身.状态=设置壳状态()

    def 读快照(自身)->设置壳状态:
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 订(自身,监听:可调用)->可调用:
        '自己广播的这条事件。带载荷的广播在这里转成无参回调，只此一处'
        def 变化(*_忽略:object):
            '广播不带载荷，转成无参回调'
            监听()
        return 自身.上下文.监听(壳变了,变化)

    def 打开(自身):
        '打开设置，选中分区不动'
        自身.状态.打开=True
        自身.上下文.广播(壳变了)

    def 关闭(自身):
        '关掉并清掉当前分区'
        自身.状态.打开=False
        自身.状态.活动分区标识=None
        自身.上下文.广播(壳变了)

    def 选择分区(自身,标识:object):
        '选中分区，开关不动'
        自身.状态.活动分区标识=标识
        自身.上下文.广播(壳变了)

    def 打开分区(自身,标识:object):
        '打开并选中分区'
        自身.状态.活动分区标识=标识
        自身.状态.打开=True
        自身.上下文.广播(壳变了)


class 通用设置界面插件:
    '关掉本插件的自动设置页，登记设置词典、壳层、通用分区与桌面更新'
    依赖=['slots','configForms','shortcuts','sessions']
    Config=通用设置配置

    def __init__(自身,上下文:上下文,配置值:通用设置配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 接线(子上下文:上下文):
            '把 auto 设为 false，绑到本纤程'
            def 挂()->可调用:
                '登记呈现策略，拆除器由 configure 交回'
                return 子上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
            子上下文.副作用(挂)
        上下文.依赖启动(['settings'],接线)
        #开发者工具和当前版本都挂在通用区。版本跟在核心偏好后面
        def 登记开发者工具()->object:
            '通用区里的代码工作视图开关'
            def 注入(*位置参数:object)->dict:
                '份额只给服务对象：读、写、订阅都归它自己'
                偏好=上下文.configForms.developerTools
                return {
                    '开发者工具偏好':偏好,
                }
            return 上下文.slots.register({
                'name':'settings.general.item',
                'id':'developer-tools',
                'order':15,
                'inject':注入,
            },开发者工具行.开发者工具行)
        上下文.slots.inject('settings.general.item',登记开发者工具)
        def 登记版本()->object:
            '版本信息跟在核心偏好后面'
            return 上下文.slots.register({
                'name':'settings.general.item',
                'id':'current-version',
                'order':100,
            },当前版本行.当前版本行)
        上下文.slots.inject('settings.general.item',登记版本)
        def 读连接()->str:
            '本进程就是宿主，没有远程连接可掉'
            return 'connected'
        连接状态=读连接()
        桌面=桌面更新.桌面更新源(上下文,None)
        def 挂桌面()->可调用:
            '拆除时拆掉载体订阅'
            def 拆():
                '忽略之后到达的状态'
                桌面.拆除()
            return 拆
        上下文.副作用(挂桌面,'ui-settings-general: desktop update carrier')
        def 登记角标()->object:
            '折叠侧栏上的更新点。先占位，数据随后再填'
            def 注入(*位置参数:object)->dict:
                '桌面更新对象与连接状态。连接状态在本进程里是常量'
                return {
                    '桌面更新':桌面,
                    '连接状态':连接状态,
                }
            return 上下文.slots.register({
                'name':'sidebar.toggle.badge',
                'inject':注入,
            },桌面更新指示器.桌面更新角标)
        上下文.slots.inject('sidebar.toggle.badge',登记角标)
        def 接页面(页面:object):
            '框架已经在。这里只读桌面更新，失败写进角标'
            if 页面 is None:
                raise 异常.通用设置错误('调用方没有传入页面')
            try:
                载体=getattr(页面.窗口,'dshDesktop',None)
                #缺属性是 undefined，不是 None。undefined 为假，再读属性会抛
                桥=None
                if 载体 and 载体.protocolVersion==1:
                    更新=载体.updates
                    if 更新:
                        桥=更新
                桌面.接桥(桥)
            except Exception as 错误:
                桌面.记失败(str(错误))
        from ..ui_渲染器 import 挂载工具
        挂载工具.挂接上页面(上下文,接页面,'ui-settings-general: 页面钩子')
        文档控制器=文档存储.设置文档存储(上下文)
        文档注入=None
        if 文档控制器 is not None:
            def 文档注入面(*位置参数:object)->dict:
                '文档存储对象，读与订阅都归它自己'
                return {
                    '文档存储':文档控制器,
                }
            文档注入=文档注入面
        def 挂文档()->可调用:
            '拆除时停止跟随镜像'
            def 拆():
                '没有控制器就不用拆'
                if 文档控制器 is not None:
                    文档控制器.拆除()
            return 拆
        上下文.副作用(挂文档,'ui-settings-general: document action directory')
        壳存储=设置壳存储(上下文)
        def 壳注入(*位置参数:object)->dict:
            '服务对象与常量。分区和引导的派生在读的时候从槽位服务算'
            def 打开更新():
                '请求壳层拥有的更新动作'
                桌面.打开()
            def 重连()->object:
                '本树没有远程连接可重连'
                return None
            return {
                'reconnect':重连,
                '壳存储':壳存储,
                '快捷键':上下文.shortcuts,
                '槽位':上下文.slots.只读面(),
                '桌面更新':桌面,
                '连接状态':连接状态,
                '会话面':上下文.sessions,
            }
        def 登记设置()->可调用:
            '占住 sidebar.settings，并登记打开设置命令'
            def 快捷标签()->str:
                '命令上的打开设置'
                return '打开设置'
            def 解析(命令上下文:dict)->dict:
                '别的模态挡住时不处理。设置已开则关栈顶，否则打开'
                模态=命令上下文['modal']
                if 模态 is not None and 模态!='settings':
                    return {'status':'blocked','reason':'modal'}
                def 执行():
                    '关掉设置模态或打开设置'
                    if 模态=='settings':
                        目标=命令上下文.get('target')
                        if 目标 is None:
                            raise 异常.通用设置错误('调用方没有传入页面')
                        模态层.关栈顶模态(目标.ownerDocument)
                    else:
                        壳存储.打开()
                return {'status':'handled','run':执行}
            卸命令=上下文.shortcuts.register({
                'id':'settings.open',
                'label':快捷标签,
                'aliases':['settings','preferences'],
                'defaults':{
                    'desktop:macos':{'code':'Comma','modifiers':['primary']},
                    'desktop:windows':{'code':'Comma','modifiers':['primary']},
                    'desktop:linux':{'code':'Comma','modifiers':['primary']},
                    'web:macos':{'code':'Comma','modifiers':['primary','alt']},
                    'web:windows':{'code':'Comma','modifiers':['primary','alt']},
                },
                'regions':['page','editable','terminal'],
                'modals':['settings'],
                'resolve':解析,
            })
            卸槽=上下文.slots.register({
                'name':'sidebar.settings',
                'children':{
                    'settings.launcher':{'kind':'single','scope':'root'},
                    'settings.trigger':{'kind':'single','scope':'root'},
                    'settings.onboarding':{'kind':'list','scope':'root'},
                },
                'inject':壳注入,
            },设置根.设置根)
            def 登记面板()->object:
                '设置对话框占 shell.overlay，自己声明内部四个子槽'
                return 上下文.slots.register({
                    'name':'shell.overlay',
                    'id':'settings-panel',
                    'children':{
                        'settings.header':{'kind':'single','scope':'root'},
                        'settings.action':{'kind':'list','scope':'root'},
                        'settings.close':{'kind':'single','scope':'root'},
                        'settings.section':{'kind':'list','scope':'root'},
                    },
                    'inject':壳注入,
                },设置触发器与面板.设置面板)
            上下文.slots.inject('shell.overlay',登记面板)
            def 卸():
                '卸命令和设置槽'
                卸命令()
                卸槽()
            return 卸
        上下文.slots.inject('sidebar.settings',登记设置)
        def 登记触发()->object:
            '触发器里的图标和文字'
            return 上下文.slots.register({
                'name':'settings.trigger',
            },壳层.触发内容)
        上下文.slots.inject('settings.trigger',登记触发)
        def 登记页眉()->object:
            '面板标题'
            return 上下文.slots.register({
                'name':'settings.header',
            },壳层.页眉内容)
        上下文.slots.inject('settings.header',登记页眉)
        if 文档注入 is not None:
            def 登记文档()->object:
                '打开配置文件'
                return 上下文.slots.register({
                    'name':'settings.action',
                    'id':'open-document',
                    'order':0,
                    'inject':文档注入,
                },文档动作.文档动作)
            上下文.slots.inject('settings.action',登记文档)
        def 登记关闭()->object:
            '关闭按钮的隐藏名字'
            return 上下文.slots.register({
                'name':'settings.close',
            },壳层.关闭标签)
        上下文.slots.inject('settings.close',登记关闭)
        def 登记通用()->object:
            '通用设置这一节'
            def 导航名()->str:
                '导航上的通用设置'
                return '通用设置'
            return 上下文.slots.register({
                'name':'settings.section',
                'id':'general',
                'order':0,
                'label':导航名,
                'children':{'settings.general.item':{'kind':'list','scope':'root'}},
            },常规条目分区.常规条目分区)
        上下文.slots.inject('settings.section',登记通用)

default=通用设置界面插件
