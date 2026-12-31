'登记工作区目录按钮，以及文档和投递文件的打开按钮。'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...宿主.在应用中打开 import 图标前缀
lazy from . import (
    异常,
    应用列表,
    控制器,
    打开路径,
    文件应用,
    打开目标按钮,
    样式_打开目标按钮,
    在应用中打开动作,
    打开路径动作,
    打开路径空动作,
    文件路由动作,
)
lazy from .控制器 import 应用变了
lazy from .在应用中打开动作 import 在应用中打开动作,快捷键变了
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '异常','应用列表','控制器','打开路径','文件应用','打开目标按钮','样式_打开目标按钮',
    '在应用中打开动作','打开路径动作','打开路径空动作','文件路由动作',
    '会话头打开动作','在应用中打开界面插件',
]

会话列表变了='session/list-changed'#会话列表适配层广播


class 会话头打开动作(在应用中打开动作):
    '''会话头上的目录按钮。没有工作区目录时不画。
    目录取自会话列表快照里这一会话的 cwd。'''
    必需份额=('会话面','会话标识','控制器','快捷键',
        'launch','choose','iconUrl')
    __监听事件__=(会话列表变了,应用变了,快捷键变了)

    def 取路径(自身)->str|None:
        '这一会话的工作区目录。会话不在表里或没有 cwd 时没有目录'
        状态=自身.属性['会话面'].list.取快照()
        if 'byId' not in 状态:
            return None
        按标识=状态['byId']
        标识=自身.属性['会话标识']
        if 标识 not in 按标识:
            return None
        行=按标识[标识]
        if 'cwd' not in 行:
            return None
        return None if 行['cwd'] is None else str(行['cwd'])

    def 要画(自身,规格:object)->bool:
        '没有工作区目录时不画'
        return 自身.取路径() is not None


class 在应用中打开界面插件:
    '登记工作区目录按钮，以及文档和投递文件的打开按钮'
    依赖=['sessions','slots','sessionController','shortcuts','layout']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        页控制器=控制器.在应用中打开控制器(上下文)
        页控制器.加载()
        路径控制器=打开路径.在应用中打开路径控制器(上下文,上下文.sessionController)

        def 命令名()->str:
            '快捷键可见名称'
            return '在本地打开'

        def 解析()->dict:
            '正在打开就挡住。没有工作区或本地应用也挡住'
            if 页控制器.读操作().阶段=='busy':
                return {'status':'blocked','reason':'正在打开工作区'}
            面板=上下文.layout.读活动面板标识()
            if 面板 is not None:
                return {'status':'blocked','reason':'当前工作区或本地应用不可用'}
            按标识=上下文.sessions.list.取快照()['byId']
            会话=None
            for 行 in 按标识.values():
                主=0
                if 'mainView' in 行['retainedBy']:
                    主=行['retainedBy']['mainView']
                if 主>0:
                    会话=行
                    break
            应用标识=页控制器.当前应用()
            目录=None
            if 会话 is not None and 'cwd' in 会话:
                目录=会话['cwd']
            if not 目录 or 应用标识 is None:
                return {'status':'blocked','reason':'当前工作区或本地应用不可用'}

            def 跑():
                '在记住的应用里打开当前工作区'
                try:
                    页控制器.启动(应用标识,目录)
                except Exception as 错误:
                    上下文.日志.警告('open-in-app: 打开工作区被拒绝',错误)

            return {'status':'handled','run':跑}

        def 登记命令()->object:
            '登记在本地打开工作区'
            return 上下文.shortcuts.register({
                'id':'workspace.openLocal',
                'label':命令名,
                'aliases':['open workspace locally','open in app'],
                'defaults':{
                    'desktop:macos':{'code':'KeyO','modifiers':['primary','alt']},
                    'desktop:windows':{'code':'KeyO','modifiers':['primary','alt']},
                    'desktop:linux':{'code':'KeyO','modifiers':['primary','alt']},
                    'web:macos':{'code':'KeyO','modifiers':['primary','shift']},
                    'web:windows':{'code':'KeyO','modifiers':['primary','shift']},
                },
                'regions':['page','editable'],
                'modals':[],
                'resolve':解析,
            })

        上下文.副作用(登记命令,'open-in-app: workspace command')

        def 图标网址(应用标识:object)->str:
            '已安装应用的图标地址'
            return 图标前缀+'/'+str(应用标识)

        def 目录注入(*位置参数:object)->dict:
            '会话头和文件树共用的应用表、选择和启动'
            return {
                '会话面':上下文.sessions,
                '控制器':页控制器,
                '快捷键':上下文.shortcuts,
                'launch':页控制器.启动,
                'choose':页控制器.选定,
                'iconUrl':图标网址,
                '上下文':上下文,
            }

        def 挂会话头()->object:
            '登记会话头部的目录按钮'
            return 上下文.slots.register({
                'name':'conversation.session.header.utilities',
                'id':'open-in-app',
                'order':-10,
                'inject':目录注入,
            },会话头打开动作)

        上下文.slots.inject('conversation.session.header.utilities',挂会话头)

        def 挂文件树()->object:
            '登记文件树动作里的目录按钮'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.files.actions',
                'id':'open-in-app',
                'inject':目录注入,
            },在应用中打开动作)

        上下文.slots.inject('sidebar.right.tab.files.actions',挂文件树)

        查询应用=路径控制器.查询应用
        打开这一路径=路径控制器.打开路径
        加载桌面=路径控制器.加载

        def 路径注入(*位置参数:object)->dict:
            '文档预览两处共用的桌面查询和打开'
            return {
                '路径控制器':路径控制器,
                'loadDesktop':加载桌面,
                'openPath':打开这一路径,
                'applications':查询应用,
                '上下文':上下文,
            }

        def 挂文档动作()->object:
            '登记文档头上的打开按钮'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document.actions',
                'id':'open-in-app',
                'inject':路径注入,
            },打开路径动作)

        上下文.slots.inject('sidebar.right.tab.document.actions',挂文档动作)

        def 挂不可预览()->object:
            '登记不能预览时的打开按钮'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document.unpreviewable',
                'id':'open-in-app',
                'inject':路径注入,
            },打开路径空动作)

        上下文.slots.inject('sidebar.right.tab.document.unpreviewable',挂不可预览)

        def 文件路由注入(*位置参数:object)->dict:
            '投递文件动作只拿本插件的上下文'
            return {'上下文':上下文}

        def 挂投递文件()->object:
            '登记投递文件上的打开按钮'
            return 上下文.slots.register({
                'name':'deliverables.file.actions',
                'id':'open-in-app',
                'inject':文件路由注入,
            },文件路由动作)

        上下文.slots.inject('deliverables.file.actions',挂投递文件)

        def 挂审阅文件()->object:
            '登记变更审阅文件上的打开按钮'
            return 上下文.slots.register({
                'name':'deliverables.review.file.actions',
                'id':'open-in-app',
                'inject':文件路由注入,
            },文件路由动作)

        上下文.slots.inject('deliverables.review.file.actions',挂审阅文件)


default=在应用中打开界面插件
