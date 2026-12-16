'宿主插件入口：登记任务页、页眉目录、右栏详情、回合卡、行标记和删除横幅'
from ..选择器.目录源 import 创建目录源
from ..任务.任务标签绑定 import 任务标签绑定
from ..任务.任务管理页 import 任务管理页
from ..任务.任务管理图标 import 任务管理图标
from ..日程.日程回合 import 日程回合定义
from ..日程.日程回合卡 import 日程回合卡
from ..日程.日程任务标签 import 日程任务标签
from ..日程.日程任务标签标题 import 日程任务标签标题
from ..日程.会话日程标记 import 会话日程标记
from ..日程.会话日程悬停 import 会话日程悬停
from .定义 import 任务标识,任务种类
from .删除提示 import 删除提示,提示变了
from .会话链接 import 会话链接状态
from .日程目录动作 import 日程目录动作

__all__=['日程界面插件']

面板标识='schedules'


class 日程界面插件:
    '登记任务页、页眉目录、右栏详情、回合卡、行标记和删除横幅'
    依赖=[
        'slots','conversation','uiConversation','uiWorkspace',
        'sessions','workspaceRegistry','sidebarRightTabs','sidebarRight',
    ]

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #删除结果只留在本插件的横幅上，换一条就广播
        上下文=自身.上下文
        提示={'值':None,'序号':0}#本插件唯一的横幅状态，变化由广播告知

        def 发布提示(下一份):
            '换一条横幅并广播'
            提示['值']=下一份
            上下文.广播(提示变了)

        def 报告(结局):
            'pending 不弹。删成或失败各记一条'
            if 结局=='pending':
                return
            提示['序号']=提示['序号']+1
            种类='deleted' if 结局=='deleted' else 'deleteFailed'
            发布提示({'kind':种类,'seq':提示['序号']})

        def 关掉提示():
            '横幅自己倒计时结束'
            发布提示(None)

        def 报告删除(原删除):
            '删除落定后走同一条横幅'
            def 包装(标识):
                '等删除返回再报告'
                结局=原删除(标识)
                报告(结局)
                return 结局
            return 包装

        #本树没有远端目录时，列出、删除和订阅直接抛或空退
        def 删除目录项(标识):
            '按目录里的会话标识删除'
            快照=管理.读快照()
            记录=None
            for 项 in 快照['records']:
                if 项['id']==标识:
                    记录=项
                    break
            if 记录 is None:
                return {'ok':True,'value':{'id':标识,'deleted':False,'code':'schedule_not_found'}}
            raise RuntimeError('本树没有 schedule.delete')

        def 订变更(监听):
            'schedule/changed'
            return 上下文.监听('schedule/changed',监听)

        def 订重置(监听):
            '连接重置'
            def 退订():
                '本树没有连接重置'
                return None
            return 退订

        def 列目录():
            '宿主任务目录'
            raise RuntimeError('本树没有 schedule.catalog')

        管理=创建目录源(上下文,{
            '列出':列目录,
            '删除':删除目录项,
            '变更时':订变更,
            '重置时':订重置,
        })
        def 挂目录源():
            '卸下时拆掉远端订阅'
            def 拆():
                '停止发布'
                管理.拆除()
            return 拆
        上下文.副作用(挂目录源,'ui-schedule: catalog source')

        #更新、历史和打开会话收成详情要的动作
        def 更新任务(请求):
            '写入后若结果已定，按当时的读取序号再拉目录'
            raise RuntimeError('本树没有 schedule.update')

        def 读历史(请求):
            '投递历史'
            raise RuntimeError('本树没有 schedule.history')

        def 打开会话(标识):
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

        def 活动页(会话标识):
            '这一会话还开着的页'
            return [页['id'] for 页 in 上下文.sidebarRight.tabsIn(会话标识)]

        绑定=任务标签绑定(活动页)

        #右栏种类、正文和标题共用这一份绑定
        def 登记横幅():
            '删除结果留在壳上'
            def 注入(*位置参数):
                '横幅只拿提示与关掉'
                return {'提示':提示,'dismiss':关掉提示}
            return 上下文.slots.register({
                'name':'shell.overlay','id':'schedule.delete-toast','inject':注入,
            },删除提示)

        上下文.slots.inject('shell.overlay',登记横幅)

        def 登记种类():
            '右栏任务页种类。标签页标题在标题座位上再换成任务名'
            def 标题():
                '打开时的占位标题'
                return '任务详情'
            return 上下文.sidebarRightTabs.register({
                'id':任务标识,'kind':任务种类,'priority':'builtin','title':标题,
            })

        上下文.effect(登记种类,'ui-schedule: task tab type')

        def 登记任务页():
            '右栏正文'
            def 注入(会话标识,*位置参数):
                '详情动作加上页绑定'
                return {**详情,'taskBindings':绑定,'sessionId':会话标识}
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab','key':任务标识,'inject':注入,
            },日程任务标签)

        上下文.slots.inject('sidebar.right.pane.tab',登记任务页)

        def 登记任务标题():
            '右栏标题'
            def 注入(会话标识,*位置参数):
                '标题只读目录、绑定与这一页的签'
                return {**详情,'taskBindings':绑定,'sessionId':会话标识}
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab.title','key':任务标识,'inject':注入,
            },日程任务标签标题)

        上下文.slots.inject('sidebar.right.pane.tab.title',登记任务标题)

        #主栏任务页与侧栏入口
        def 登记任务管理():
            '主栏任务页。新建去开一条会话'
            def 注入(*位置参数):
                '详情动作加上新建会话'
                def 新建():
                    '没有创建表'
                    上下文.uiWorkspace.startSession()
                return {**详情,'onNewTask':新建}
            return 上下文.slots.register({
                'name':'main','key':面板标识,'inject':注入,
            },任务管理页)

        上下文.slots.inject('main',登记任务管理)

        def 登记面板():
            '侧栏面板入口'
            def 标签():
                '面板名用中文表原文'
                return '自动化任务'
            return 上下文.slots.register({
                'name':'sidebar.panellist','id':面板标识,'order':10,'label':标签,
            },任务管理图标)

        上下文.slots.inject('sidebar.panellist',登记面板)
        #回合卡、页眉提醒、行标记和悬停共用目录源
        上下文.uiConversation.events.register(日程回合定义)

        def 登记回合卡():
            '回合尾的创建卡'
            def 注入(会话标识,*位置参数):
                '打开这一会话的任务页'
                def 打开详情(标识):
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

        def 登记页眉():
            '当前会话自己的活动提醒'
            def 注入(会话标识,*位置参数):
                '这一会话单独列活动任务'
                def 打开详情(标识):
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

        def 注入目录():
            '可见行共用这一次目录'
            return {'目录源':管理}

        def 登记标记():
            '会话行时钟'
            return 上下文.slots.register({
                'name':'sidebar.session.row.leading','id':'schedule-mark','order':10,
                'inject':注入目录,
            },会话日程标记)

        上下文.slots.inject('sidebar.session.row.leading',登记标记)

        def 登记悬停():
            '悬停卡里的任务'
            return 上下文.slots.register({
                'name':'sidebar.session.row.hover','id':'schedule-tasks','order':10,
                'inject':注入目录,
            },会话日程悬停)

        上下文.slots.inject('sidebar.session.row.hover',登记悬停)

default=日程界面插件
