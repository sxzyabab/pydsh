'侧边聊天的装配：宿主服务与界面面都在这一处挂进同一棵树'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...客户端.ui_基础界面组件 import 具名图标
lazy from .服务 import 侧边聊天服务
lazy from .异常 import 侧边聊天错误
lazy from .引导入口 import 对话气泡字形,快捷标识,侧边对话引导入口
lazy from .控制器 import 侧边聊天控制器
lazy from .插入动作 import 侧边插入动作
lazy from .标签标题 import 侧边会话标题
lazy from .面板分区 import 登记分区
lazy from .通知浮层 import 侧边聊天浮层
lazy from .页面_侧边会话 import 侧边对话内容,侧边会话页
lazy from .资源 import 注册侧边会话资源,解析侧边会话地址,侧边会话地址前缀
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['插件标识','页签种类','侧边聊天插件','命令名','命令说明']

插件标识='@deepseek-ai/dsh-client-ui-sidechat'#槽位与页签类型上的身份，保持原文
页签种类='sidechat'
侧边标题前缀='侧边对话'


def 命令名()->str:
    '斜杠命令在菜单里显示的名字'
    return 侧边标题前缀


def 命令说明()->str:
    '斜杠命令的一行说明'
    return '从当前对话分出一场侧边对话'


def 页签类型名(地址:object=None)->str:
    '侧栏里这一类页签的类型名'
    return 侧边标题前缀


def 开始页说明()->str:
    '开始页卡片上的一行说明'
    return '从当前对话分一支出去，单独提问不影响主线'


def 注册命令(上下文:上下文,控制器:侧边聊天控制器)->object:
    '/side：始终可点，来源不允许时由控制器提示'
    def 始终可用(_会话:object)->bool:
        return True

    def 执行(会话:dict):
        '从这一场会话分一场侧边对话'
        控制器.创建(会话['sessionId'])

    return 上下文.commandUi.register({
        'name':'side',
        'label':命令名,
        'description':命令说明,
        'icon':具名图标.队列14(),
        'available':始终可用,
        'ui':{'kind':'action','run':执行},
    })


def 注册快捷键(上下文:上下文,控制器:侧边聊天控制器)->object:
    '新建侧边对话：macOS 上 ⌥⌘S，其余平台 Ctrl+Alt+S'
    def 标签()->str:
        return 侧边标题前缀

    def 解析(输入:dict)->dict:
        '没有当前会话就挡住'
        目标=上下文.sidebarRight.命令目标(输入.get('target'))
        if 目标==None:
            return {'status':'blocked','reason':'请先选择会话'}

        def 执行():
            '从目标所在的会话分一场'
            控制器.创建(目标['sessionId'])

        return {'status':'handled','run':执行}

    绑定={'code':'KeyS','modifiers':['primary','alt']}
    return 上下文.shortcuts.register({
        'id':快捷标识,
        'label':标签,
        'aliases':['side conversation','sidechat','side'],
        'regions':['page','editable','terminal'],
        'modals':[],
        'defaults':{
            'desktop:macos':绑定,'desktop:windows':绑定,'desktop:linux':绑定,
            'web:macos':绑定,'web:windows':绑定,
        },
        'resolve':解析,
    })


def 注册右键菜单(上下文:上下文,控制器:侧边聊天控制器)->object:
    '侧边对话行上的改名、复制标识与归档'
    def 走改名(会话标识:str,行:dict)->可调用:
        '打开改名框，初稿取行上的持久标题'
        def 跑():
            控制器.请求重命名(会话标识,行.get('title') or '',行['displayTitle'])
        return 跑

    def 走复制(会话标识:str)->可调用:
        '把标识写进剪贴板'
        def 跑():
            控制器.复制会话标识(会话标识)
        return 跑

    def 走归档(会话标识:str)->可调用:
        '静默归档，必要时改成先确认'
        def 跑():
            控制器.归档(会话标识)
        return 跑

    def 解析(目标:dict,信号:object)->list:
        '按当前行决定给哪几项'
        会话标识=目标['sessionId']
        行=上下文.sessions.list.取快照()['byId'].get(会话标识)
        if 行==None:
            return []
        动作=[{
            'id':'rename','label':'重命名','icon':{'key':'workspace.rename'},
            'run':走改名(会话标识,行),
        },{
            'id':'copy','label':'复制会话标识','icon':{'key':'workspace.copy'},
            'separatorBefore':True,'run':走复制(会话标识),
        }]
        if 会话标识 not in 上下文.workspaceRegistry.归档会话标识列:
            动作.append({
                'id':'archive','label':'归档','icon':{'key':'workspace.archive'},
                'separatorBefore':True,'run':走归档(会话标识),
            })
        return 动作

    return 上下文.contextMenus.register({
        'id':'sidechat.menu','target':页签种类,'order':200,'resolve':解析,
    })


def 注册界面(上下文:上下文,宿主:侧边聊天服务)->侧边聊天控制器:
    '控制器先建，再按依赖顺序登记各面。宿主是刚启动的 sidechat 服务'
    控制器=侧边聊天控制器(上下文,宿主)

    def 释放控制器()->可调用:
        '卸下时停掉控制器'
        return 控制器.拆除
    上下文.副作用(释放控制器,'sidechat: control')

    def 登记命令(子上下文:上下文):
        '命令界面就绪后才登记 /side'
        def 挂命令()->object:
            '把 /side 挂进命令界面'
            return 注册命令(子上下文,控制器)
        子上下文.副作用(挂命令,'sidechat: /side command')
    上下文.依赖启动(['commandUi'],登记命令)

    def 登记资源()->object:
        'sidechat 协议的地址每次打开都持留子会话'
        def 已归档(子标识:str)->bool:
            '工作区归档集里有它就算已归档'
            return 子标识 in 上下文.workspaceRegistry.归档会话标识列

        def 归档后(子标识:str):
            '已归档的子会话不持留，改成关掉页签'
            控制器.关闭页签(子标识)
        return 注册侧边会话资源(上下文,已归档,归档后)
    上下文.副作用(登记资源,'sidechat: resources')

    def 登记页签类型()->object:
        '右栏里的一种页签，开始页上带一张卡片'
        def 能打开(地址:object)->bool:
            '只有本协议的地址才认领'
            return 解析侧边会话地址(地址) is not None
        return 上下文.sidebarRightTabs.登记(
            插件标识,
            页签种类,
            页签类型名,
            模式表=(侧边会话地址前缀+'**',),
            可打开=能打开,
            向导表=(
                {
                    'id':'new','order':40,'commandId':快捷标识,
                    'title':页签类型名,'description':开始页说明,
                    'icon':对话气泡字形,
                },
            ),
        )
    上下文.副作用(登记页签类型,'sidechat: tab type')

    def 登记关闭钩()->object:
        '关掉这场侧边对话在本窗口的最后一个页签时问一次宿主'
        def 关闭(会话标识:str,标签:dict):
            '宿主按自己的日志判断这场用过没有。先确认这是最后一个页签'
            子标识=解析侧边会话地址(标签.get('contentId'))
            if 子标识==None:
                return
            if not 控制器.是最后一个页签(子标识,会话标识,标签.get('id')):
                return
            try:
                宿主.archiveUnused({'sessionId':子标识})
            except Exception as 错误:
                上下文.日志.警告('侧边聊天：关页签时的无用归档没有成功',错误)
        return 上下文.sidebarRight.登记关闭钩(页签种类,关闭)
    上下文.副作用(登记关闭钩,'sidechat: auto-archive unused on tab close')

    def 登记快捷键()->object:
        '快捷键的拆除器由快捷键服务交出'
        return 注册快捷键(上下文,控制器)
    上下文.副作用(登记快捷键,'sidechat: shortcut')

    def 资源注入(*位置参数:object)->dict:
        '页签正文读资源服务'
        return {'资源':上下文.resources}

    def 标题注入(*位置参数:object)->dict:
        '标题读会话行与会话状态'
        return {'会话面':上下文.sessions,'状态':上下文.uiSession}

    def 登记对话槽()->object:
        '嵌入式对话内容。页签正文把它当子槽声明出去'
        def 登记()->object:
            '一次嵌入式对话内容'
            return 上下文.slots.register({'name':'sidechat.conversation'},侧边对话内容)
        return 上下文.slots.inject('sidechat.conversation',登记)

    def 登记正文()->object:
        '页签正文。声明嵌入式对话子槽，正文里的 renderSlot 才有地方落'
        def 登记()->object:
            '一格侧边对话正文'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab',
                'key':插件标识,
                'children':{'sidechat.conversation':{'kind':'single','scope':'session'}},
                'inject':资源注入,
            },侧边会话页)
        return 上下文.slots.inject('sidebar.right.pane.tab',登记)

    def 登记标题()->object:
        '页签标题。会话行与状态都从注入面现读'
        def 登记()->object:
            '一格侧边对话标题'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab.title',
                'key':插件标识,
                'inject':标题注入,
            },侧边会话标题)
        return 上下文.slots.inject('sidebar.right.pane.tab.title',登记)

    def 登记开始页()->object:
        '开始页上的侧边对话卡片'
        def 注入(会话标识:str,*位置参数:object)->dict:
            '卡片要会话、控制器与快捷键目录'
            return {'会话标识':会话标识,'控制器':控制器,'快捷键':上下文.shortcuts}

        def 登记()->object:
            '按供应方身份占一格'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.guide.entry',
                'key':插件标识,
                'inject':注入,
            },侧边对话引导入口)
        return 上下文.slots.inject('sidebar.right.tab.guide.entry',登记)

    def 登记浮层()->object:
        '提示与两张对话框挂在壳的覆盖层上'
        def 注入(*位置参数:object)->dict:
            return {'控制器':控制器}

        def 登记()->object:
            '一块覆盖层，按控制器状态画'
            return 上下文.slots.register({
                'name':'shell.overlay','id':'sidechat.notice','inject':注入,
            },侧边聊天浮层)
        return 上下文.slots.inject('shell.overlay',登记)

    def 登记插入动作()->object:
        '助手回复上的“插入到主对话”'
        def 注入(会话标识:str,*位置参数:object)->dict:
            '这一条回复的会话、对话绑定与控制器的现读面。消息号由槽的拥有方给'
            绑定=上下文.sessions.binding(会话标识)
            if 绑定==None:
                return {}
            return {
                'sessionId':会话标识,
                '会话面':上下文.sessions,
                '对话':上下文.uiConversation.binding(绑定),
                '控制器':控制器,
                '工作区':上下文.workspaceRegistry,
            }

        def 登记()->object:
            '插在评分动作之后'
            return 上下文.slots.register({
                'name':'conversation.chat.assistant-actions',
                'id':'sidechat.insert','order':30,'inject':注入,
            },侧边插入动作)
        return 上下文.slots.inject('conversation.chat.assistant-actions',登记)

    def 菜单触发(目标:object)->object:
        '右键手势属性，交给会话面板的每一行'
        return 上下文.contextMenus.getTriggerProps(目标)

    def 登记面板分区()->object:
        '会话面板里的侧边对话分区'
        return 登记分区(上下文,上下文.sidebarRight,菜单触发)

    def 登记归档页签()->object:
        '已归档的侧边对话在本窗口还开着页签时，把它关掉'
        def 工作区变了(*_忽略:object):
            控制器.关闭已归档页签()
        return 上下文.监听('workspaces/changed',工作区变了)

    def 批量登记():
        '这几条互不依赖，一起挂'
        yield 登记对话槽()
        yield 登记正文()
        yield 登记标题()
        yield 登记开始页()
        yield 登记浮层()
        yield 登记插入动作()
        yield 登记面板分区()
        yield 登记归档页签()
    上下文.副作用(批量登记,'sidechat: UI faces')

    def 登记右键菜单()->object:
        '右键菜单的拆除器由菜单服务交出'
        return 注册右键菜单(上下文,控制器)
    上下文.副作用(登记右键菜单,'sidechat: row menu')
    return 控制器


class 侧边聊天插件:
    '宿主服务与界面面一起登记。文件末尾的 default 指向这一类'
    依赖=[
        'slots','sessions','uiSession','uiConversation','uiWorkspace','conversation',
        'resources','sidebarRight','sidebarRightTabs','shortcuts','commandUi',
        'contextMenus','workspaceRegistry','sessionController',
        'sessionProjections','sessionQuery','agents','agentDefaultModel','systemPrompt',
    ]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身)->侧边聊天控制器:
        '先启动宿主服务，再登记界面面。宿主服务自己声明它要的那些依赖'
        上下文=自身.上下文
        上下文.启动插件(侧边聊天服务)
        宿主=上下文.get('sidechat')
        if 宿主==None:
            raise 侧边聊天错误(
                '侧边聊天的宿主服务没有起来：界面半边要它做分叉与归档')
        return 注册界面(上下文,宿主)


default=侧边聊天插件
