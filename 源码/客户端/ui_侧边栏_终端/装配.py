'把终端页签、快捷键和三个侧栏席位登记进这一棵树'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .终端图标 import 终端图形#引导卡片上的终端图形
lazy from .终端引导 import 终端引导
lazy from .终端标题 import 终端标题
lazy from .按页终端体 import 按页终端体#正文挂上之后才建，并按页留下
lazy from ..ui_侧边栏_右侧 import 页签变了
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .终端视图.模型 import 终端视图

__all__=['侧边栏终端界面插件']


class 侧边栏终端界面插件:
    '登记终端类型、快捷键、可观察视图和侧栏席位'
    依赖=['slots','sidebarRight','sidebarRightTabs','theme','shortcuts','terminalController','sessionController']

    def __init__(自身,上下文:上下文,配置值:object|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        from .终端视图 import 客户端终端,本树终端调用#插件生效时再装模型，避免包导入阶段互相拉起
        客户端终端(上下文,本树终端调用(上下文))
        def 装页面接入():
            '每页到达时读这一页的存储'
            from ..ui_渲染器 import 挂载工具
            挂载工具.挂接上页面(上下文,上下文.webTerminals.接上页面,'ui-sidebar-terminal: 页面接上')
        装页面接入()

        def 保住打开的终端()->object:
            '订阅打开的页签，只把终端留给模型'
            def 同步打开的终端(*_忽略:object):
                '只要 kind 为 terminal 的页签'
                打开=上下文.sidebarRight.标签清单.读()
                终端页=[]
                for 标签 in 打开:
                    if 标签['kind']=='terminal':
                        终端页.append(标签)
                上下文.webTerminals.保留标签(终端页)
            退订=上下文.监听(页签变了,同步打开的终端)
            同步打开的终端()

            def 拆除():
                '退订并清空持有'
                退订()
                上下文.webTerminals.保留标签([])
            return 拆除
        上下文.副作用(保住打开的终端,'ui-sidebar-terminal.window-holds')

        def 读取出现参数(会话标识:str,键:str)->dict|None:
            '读这一次出现带上的导航参数'
            快照=上下文.sidebarRight.标签域.出现(会话标识,{'id':键})['navigation'].读快照()
            if 'params' in 快照:
                return 快照['params']
            return None

        def 读取终端标识(会话标识:str,键:str)->object|None:
            '导航参数里有 terminalId 才返回'
            参数=读取出现参数(会话标识,键)
            if 参数 is not None and 'terminalId' in 参数:
                return 参数['terminalId']
            return None

        def 获取终端视图(会话标识:str,键:str)->终端视图:
            '按这次出现解析终端模型'
            参数=读取出现参数(会话标识,键)
            命令解释器路径=None
            if 参数 is not None and 'shellPath' in 参数:
                命令解释器路径=参数['shellPath']
            导航=上下文.sidebarRight.标签域.出现(会话标识,{'id':键})['navigation'].读快照()
            return 上下文.webTerminals.获取终端视图(
                会话标识,
                键,
                导航['address'],
                读取终端标识(会话标识,键),
                命令解释器路径,
            )

        包标识='@deepseek-ai/dsh-client-ui-sidebar-terminal'

        def 登记新建终端快捷键()->object:
            'Ctrl+` 新建终端'
            def 解析新建终端(快捷键上下文:dict)->dict:
                '没有当前会话就挡住，否则打开终端页'
                元素=快捷键上下文['target']
                if 元素==None:#注册表给的 target 在桥上可能是 undefined
                    目标点=上下文.sidebarRight.命令目标()
                else:
                    目标点=上下文.sidebarRight.命令目标(元素)
                if 目标点 is None:
                    return {'status':'blocked','reason':'请先选择会话'}

                def 打开终端页签():
                    '从当前目标打开终端'
                    上下文.sidebarRight.从目标打开标签('terminal',目标点)

                return {'status':'handled','run':打开终端页签}

            def 快捷键名称()->str:
                '命令面板里显示的名字'
                return '新建终端'

            return 上下文.shortcuts.register({
                'id':'terminal.new',
                'label':快捷键名称,
                'aliases':['new terminal','shell'],
                'defaults':{
                    'desktop:macos':{'code':'Backquote','modifiers':['control']},
                    'desktop:windows':{'code':'Backquote','modifiers':['control']},
                    'desktop:linux':{'code':'Backquote','modifiers':['control']},
                    'web:macos':{'code':'Backquote','modifiers':['control']},
                    'web:windows':{'code':'Backquote','modifiers':['control']},
                },
                'regions':['page','editable','terminal'],
                'modals':[],
                'resolve':解析新建终端,
            })
        上下文.副作用(登记新建终端快捷键,'ui-sidebar-terminal: shortcut')

        def 登记终端页签类型()->object:
            'terminal 可以多开'
            def 页签类型名()->str:
                '侧栏这一类页签显示出来的名字'
                return '终端'

            def 向导标题()->str:
                '引导卡片上的标题'
                return '新建终端'

            def 向导说明()->str:
                '引导卡片上的一行说明'
                return '在会话工作区运行命令'

            return 上下文.sidebarRightTabs.登记(
                包标识,
                'terminal',
                页签类型名,
                多开=True,
                向导表=(
                    {
                        'id':'new',
                        'order':20,
                        'title':向导标题,
                        'description':向导说明,
                        'icon':终端图形,
                    },
                ),
            )
        上下文.副作用(登记终端页签类型,'ui-sidebar-terminal.type')

        def 登记关闭页签()->object:
            '关页时结束这一路终端'
            def 关闭页签(会话标识:str,标签:dict):
                '同步安排清理'
                上下文.webTerminals.关闭(
                    会话标识,
                    标签['id'],
                    标签['contentId'],
                    读取终端标识(会话标识,标签['id']),
                )
            return 上下文.sidebarRight.登记关闭钩('terminal',关闭页签)
        上下文.副作用(登记关闭页签,'ui-sidebar-terminal.close')

        def 注入终端视图(会话标识:str,*位置参数:object)->dict:
            '这一页的模型查找。状态读法与订阅归模型与事实名自己'
            def 获取视图(键:str)->终端视图:
                '该出现的模型'
                return 获取终端视图(会话标识,键)

            return {'终端视图':获取视图}

        def 登记引导席位()->object:
            'guide.entry 席位'
            def 登记引导()->object:
                '注入命令解释器列表、偏好和快捷键目录'
                def 注入引导(会话标识:str)->dict:
                    '发现与偏好写入'
                    def 载入命令解释器(信号:object)->dict:
                        '读宿主上的命令解释器'
                        return 上下文.webTerminals.启动命令解释器(会话标识,信号)

                    def 选择命令解释器(解释器路径:str):
                        '记下这一次偏好'
                        上下文.webTerminals.选择命令解释器(解释器路径)

                    return {
                        '快捷键':上下文.shortcuts,
                        '载入命令解释器':载入命令解释器,
                        '选择命令解释器':选择命令解释器,
                    }
                return 上下文.slots.register({
                    'name':'sidebar.right.tab.guide.entry',
                    'key':包标识,
                    'inject':注入引导,
                },终端引导)
            return 上下文.slots.inject('sidebar.right.tab.guide.entry',登记引导)
        上下文.副作用(登记引导席位,'ui-sidebar-terminal.guide')

        def 登记正文席位()->object:
            'pane.tab 席位'
            def 登记正文()->object:
                '注入模型查找'
                def 注入正文(会话标识:str)->dict:
                    '这一页的模型查找'
                    return 注入终端视图(会话标识)
                return 上下文.slots.register({
                    'name':'sidebar.right.pane.tab',
                    'key':包标识,
                    'inject':注入正文,
                },按页终端体)
            return 上下文.slots.inject('sidebar.right.pane.tab',登记正文)
        上下文.副作用(登记正文席位,'ui-sidebar-terminal.body')

        def 登记标题席位()->object:
            'pane.tab.title 席位'
            def 登记标题()->object:
                '标题和正文共用同一份模型查找'
                def 注入标题(会话标识:str)->dict:
                    '标题也用同一份模型'
                    return 注入终端视图(会话标识)
                return 上下文.slots.register({
                    'name':'sidebar.right.pane.tab.title',
                    'key':包标识,
                    'inject':注入标题,
                },终端标题)
            return 上下文.slots.inject('sidebar.right.pane.tab.title',登记标题)
        上下文.副作用(登记标题席位,'ui-sidebar-terminal.title')

default=侧边栏终端界面插件
