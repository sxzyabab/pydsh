'宿主插件入口：登记任务页、页眉目录、右栏详情、回合卡、行标记和删除横幅'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..选择器.目录源 import 创建目录源
lazy from ..任务.任务标签绑定 import 任务标签绑定
lazy from ..任务.任务管理页 import 任务管理页
lazy from ..任务.任务管理图标 import 任务管理图标
lazy from ..日程.日程格式 import 日程记录
lazy from ..日程.日程回合 import 日程回合定义
lazy from ..日程.日程回合卡 import 日程回合卡
lazy from ..日程.日程任务标签 import 日程任务标签
lazy from ..日程.日程任务标签标题 import 日程任务标签标题
lazy from ..日程.会话日程标记 import 会话日程标记
lazy from ..日程.会话日程悬停 import 会话日程悬停
lazy from .定义 import 任务标识,任务种类
lazy from .删除提示 import 删除提示,横幅状态,提示变了
lazy from .会话链接 import 会话链接状态
lazy from .日程目录动作 import 日程目录动作
lazy from ..任务.任务详情规则 import 保存请求
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....日程.日程 import 日程插件

__all__=['日程界面插件']

面板标识='schedules'


def 取日程服务(上下文:上下文)->日程插件:
    '同一棵树里的宿主日程服务；还没有加载就报清楚'
    服务对象=上下文.获取服务('schedule',False)
    if 服务对象 is None:
        raise RuntimeError('日程服务尚未加载')
    return 服务对象


class 日程界面插件:
    '登记任务页、页眉目录、右栏详情、回合卡、行标记和删除横幅'
    依赖=[
        'slots','conversation','uiConversation','uiWorkspace',
        'sessions','workspaceRegistry','sidebarRightTabs','sidebarRight',
    ]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #删除结果只留在本插件的横幅上，换一条就广播
        上下文=自身.上下文
        提示=横幅状态()

        def 报告(结局:str):
            'pending 不弹。删成或失败各记一条'
            if 结局=='pending':
                return
            种类='deleted' if 结局=='deleted' else 'deleteFailed'
            提示.记(种类)
            上下文.广播(提示变了)

        def 关掉提示():
            '横幅自己倒计时结束'
            提示.关掉()
            上下文.广播(提示变了)

        def 报告删除(原删除:可调用)->可调用:
            '删除落定后走同一条横幅'
            def 包装(标识:str)->str:
                '等删除返回再报告'
                结局=原删除(标识)
                报告(结局)
                return 结局
            return 包装

        #本树直接读同一进程里的宿主日程服务，不再经远端目录
        def 删除目录项(标识:str)->dict:
            '按任务标识删除；返回目录源认的 ok 形状'
            try:
                结果=取日程服务(上下文).编辑任务({'id':标识,'action':'delete'})
            except Exception:
                return {'ok':False}
            return {'ok':True,'value':结果}

        def 订变更(监听:可调用)->可调用:
            'schedule/changed 到达就让目录源重读'
            return 上下文.监听('schedule/changed',监听)

        def 订重置(监听:可调用)->可调用:
            '连接重置'
            def 退订():
                '同进程没有连接重置'
                return None
            return 退订

        def 列目录()->dict:
            '宿主任务目录。这里一次转成记录，目录源只认对象'
            try:
                记录列表=tuple(
                    日程记录.从目录项(项)
                    for 项 in 取日程服务(上下文).读取目录()
                )
            except Exception:
                return {'ok':False}
            return {'ok':True,'value':记录列表}

        管理=创建目录源(上下文,{
            '列出':列目录,
            '删除':删除目录项,
            '变更时':订变更,
            '重置时':订重置,
        })
        def 挂目录源()->可调用:
            '卸下时拆掉远端订阅'
            def 拆():
                '停止发布'
                管理.拆除()
            return 拆
        上下文.副作用(挂目录源,'ui-schedule: catalog source')

        #更新、历史和打开会话收成详情要的动作
        def 更新任务(请求:保存请求)->dict:
            '把界面请求翻成宿主 edit，并把结果包成目录动作认的 ok 形状'
            try:
                补丁={}
                if 请求.标题 is not None:
                    补丁['title']=请求.标题
                if 请求.正文 is not None:
                    补丁['prompt']=请求.正文
                if 请求.时刻 is not None:
                    补丁['timing']=请求.时刻
                编辑请求={'id':请求.标识,'action':'update','patch':补丁}
                if 请求.期望更新于 is not None:
                    编辑请求['expectedUpdatedAt']=请求.期望更新于
                结果=取日程服务(上下文).编辑任务(编辑请求)
            except Exception:
                return {'ok':False}
            if isinstance(结果,dict) and 'kind' in 结果:
                return {'ok':True,'value':{'record':日程记录.从目录项(结果)}}
            return {'ok':True,'value':结果}

        def 读历史(请求:dict)->dict:
            '读取一页投递历史；失败由组件自己写成中文提示'
            try:
                服务请求={'id':请求['id'],'limit':请求['limit']}
                if 'before' in 请求 and 请求['before'] is not None:
                    服务请求['before']=请求['before']
                结果=取日程服务(上下文).读取投递历史(服务请求)
            except Exception:
                return {'ok':False}
            return {'ok':True,'value':结果}

        def 打开会话(标识:str):
            '会话仍在且未归档才打开'
            if 会话链接状态(标识,上下文.sessions.list.取快照(),上下文.workspaceRegistry.读列表())=='available':
                上下文.uiWorkspace.openSession(标识)

        详情={
            '目录源':管理,
            '会话面':上下文.sessions,
            '工作区注册表':上下文.workspaceRegistry,
            'onDelete':报告删除(管理.删除),
            'onRetry':管理.重试,
            'onUpdateTiming':更新任务,
            'loadHistory':读历史,
            'onOpenSession':打开会话,
        }

        def 活动页(会话标识:str)->list:
            '这一会话还开着的页'
            return [页['id'] for 页 in 上下文.sidebarRight.tabsIn(会话标识)]

        绑定=任务标签绑定(活动页)

        #右栏种类、正文和标题共用这一份绑定
        def 登记横幅()->可调用:
            '删除结果留在壳上'
            def 注入(*位置参数:object)->dict:
                '横幅只拿提示与关掉'
                return {'提示':提示,'dismiss':关掉提示}
            return 上下文.slots.register({
                'name':'shell.overlay','id':'schedule.delete-toast','inject':注入,
            },删除提示)

        上下文.slots.inject('shell.overlay',登记横幅)

        def 登记种类()->可调用:
            '右栏任务页种类。标签页标题在标题座位上再换成任务名'
            def 标题()->str:
                '打开时的占位标题'
                return '任务详情'
            return 上下文.sidebarRightTabs.register(任务标识,任务种类,标题)

        上下文.effect(登记种类,'ui-schedule: task tab type')

        def 登记任务页()->可调用:
            '右栏正文'
            def 注入(会话标识:str,*位置参数:object)->dict:
                '详情动作加上页绑定'
                return {**详情,'taskBindings':绑定,'sessionId':会话标识}
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab','key':任务标识,'inject':注入,
            },日程任务标签)

        上下文.slots.inject('sidebar.right.pane.tab',登记任务页)

        def 登记任务标题()->可调用:
            '右栏标题'
            def 注入(会话标识:str,*位置参数:object)->dict:
                '标题只读目录、绑定与这一页的签'
                return {**详情,'taskBindings':绑定,'sessionId':会话标识}
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab.title','key':任务标识,'inject':注入,
            },日程任务标签标题)

        上下文.slots.inject('sidebar.right.pane.tab.title',登记任务标题)

        #主栏任务页与侧栏入口
        def 登记任务管理()->可调用:
            '主栏任务页。新建去开一条会话'
            def 注入(*位置参数:object)->dict:
                '详情动作加上新建会话'
                def 新建():
                    '没有创建表'
                    上下文.uiWorkspace.startSession()
                return {**详情,'onNewTask':新建}
            return 上下文.slots.register({
                'name':'main','key':面板标识,'inject':注入,
            },任务管理页)

        上下文.slots.inject('main',登记任务管理)

        def 登记面板()->可调用:
            '侧栏面板入口'
            def 标签()->str:
                '面板名用中文表原文'
                return '自动化任务'
            return 上下文.slots.register({
                'name':'sidebar.panellist','id':面板标识,'order':10,'label':标签,
            },任务管理图标)

        上下文.slots.inject('sidebar.panellist',登记面板)
        #回合卡、页眉提醒、行标记和悬停共用目录源
        上下文.uiConversation.events.register(日程回合定义)

        def 登记回合卡()->可调用:
            '回合尾的创建卡'
            def 注入(会话标识:str,*位置参数:object)->dict:
                '打开这一会话的任务页'
                def 打开详情(标识:str):
                    '右栏按种类打开'
                    上下文.sidebarRight.openTab(任务种类,{'params':{'sessionId':会话标识,'id':标识}})
                return {
                    '目录源':管理,
                    'onRetry':管理.重试,
                    'openTaskDetail':打开详情,
                }
            return 上下文.slots.register({
                'name':'conversation.chat.turnTail','id':'schedule-created','order':20,
                'inject':注入,
            },日程回合卡)

        上下文.slots.inject('conversation.chat.turnTail',登记回合卡)

        def 登记页眉()->可调用:
            '当前会话自己的活动提醒'
            def 注入(会话标识:str,*位置参数:object)->dict:
                '这一会话单独列活动任务'
                def 打开详情(标识:str):
                    '页眉和任务页打开同一张详情'
                    上下文.sidebarRight.openTab(任务种类,{'params':{'sessionId':会话标识,'id':标识}})
                return {
                    '目录源':管理,
                    '会话面':上下文.sessions,
                    'sessionId':会话标识,
                    'onDelete':报告删除(管理.删除),
                    'onRetry':管理.重试,
                    'openTaskDetail':打开详情,
                }
            return 上下文.slots.register({
                'name':'conversation.session.header.utilities','id':'schedule-catalog','order':-5,
                'inject':注入,
            },日程目录动作)

        上下文.slots.inject('conversation.session.header.utilities',登记页眉)

        def 注入目录()->dict:
            '可见行共用这一次目录'
            return {'目录源':管理}

        def 登记标记()->可调用:
            '会话行时钟'
            return 上下文.slots.register({
                'name':'sidebar.session.row.leading','id':'schedule-mark','order':10,
                'inject':注入目录,
            },会话日程标记)

        上下文.slots.inject('sidebar.session.row.leading',登记标记)

        def 登记悬停()->可调用:
            '悬停卡里的任务'
            return 上下文.slots.register({
                'name':'sidebar.session.row.hover','id':'schedule-tasks','order':10,
                'inject':注入目录,
            },会话日程悬停)

        上下文.slots.inject('sidebar.session.row.hover',登记悬停)

default=日程界面插件
