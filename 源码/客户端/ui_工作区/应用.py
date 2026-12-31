'工作区插件的浏览器半。登记浏览区、挑选流、会话菜单项、行动作、对话框与提示'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..样式工具 import 剪贴板工具
lazy from .导航 import 工作区界面服务
lazy from .存储 import 工作区查看存储,行提示存储,归档确认存储,工作区动作存储
lazy from .快捷键 import 工作区快捷控制,快捷场面工具
lazy from .浏览区 import 工作区浏览区
lazy from .选择器 import 工作区选择器
lazy from .置顶会话 import 置顶会话菜单项,置顶会话行按钮
lazy from .归档会话 import 归档会话菜单项,归档会话行按钮,会话归档确认框
lazy from .分叉会话 import 分叉会话菜单项
lazy from .重命名会话 import 重命名会话菜单项,会话改名对话框
lazy from .会话标识 import 会话标识菜单项
lazy from .行动作提示 import 行动作提示
lazy from .浏览区对话框 import 工作区动作对话框
lazy from .约定 import (
    槽位_侧栏浏览区,槽位_侧栏目录流,槽位_会话菜单项,槽位_会话行动作,
    槽位_会话行前导,槽位_会话行悬停,槽位_浮层,槽位_英雄工作区,槽位_英雄目录流,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话存储
    from ...工作区.工作区 import 工作区注册表
    from ...宿主.目录选择器 import 目录选择器

__all__=['工作区界面插件']


class 工作区界面插件:
    '槽位声明到了再登记浏览区、挑选流、菜单、行动作、对话框与提示'
    依赖=[
        'slots','sessions','workspaceRegistry','directoryPicker','layout',
        'shortcuts','uiSession',
    ]

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '建四份存储与服务，再把各处登记挂到槽位声明上'
        上下文=自身.上下文
        会话:会话存储=上下文.获取服务('sessions')
        工作区:工作区注册表=上下文.获取服务('workspaceRegistry')
        自身.会话=会话
        自身.工作区=工作区
        自身.视图存储=工作区查看存储(上下文)
        自身.行提示=行提示存储(上下文)
        自身.归档请求=归档确认存储(上下文)
        自身.动作请求=工作区动作存储(上下文)
        自身.控制=工作区快捷控制(上下文)
        目录选择:目录选择器=上下文.directoryPicker
        自身.界面=工作区界面服务(
            上下文,目录选择,工作区,会话,
            自身.视图存储,自身.通知)
        自身.安装快捷键()
        自身.登记浏览区()
        自身.登记挑选流()
        自身.登记浮层()

    def 通知(自身,一条提示:dict):
        '换一条行提示'
        自身.行提示.换(一条提示)

    def 归档会话(自身,会话号:object):
        '运行中的会话先问要不要停，否则直接归档'
        绑定=自身.上下文.sessions.binding(会话号)
        if 绑定 is None:
            运行态=None
        else:
            快照=绑定.session.读快照()
            运行态=快照.正在运行 is True
        if 运行态 is True:
            摘要表=自身.会话.list.取快照()['byId']
            摘要=摘要表.get(会话号) or {}
            自身.归档请求.写({
                'sessionId':会话号,
                'displayTitle':摘要.get('displayTitle') or 会话号,
                'activity':[{'kind':'turn'}],
            })
            return
        try:
            自身.界面.archiveSession(会话号)
            自身.通知({'kind':'archived','sessionId':会话号})
        except Exception as 原因:
            自身.上下文.日志.警告('ui-workspace: 归档被拒绝',原因)

    def 打开会话(自身,会话号:object):
        '选中会话并露出对话'
        自身.界面.openSession(会话号)

    def 检索会话(自身,查询:str,信号:object)->object:
        '检索失败抛出宿主说明'
        结果=自身.会话.search(查询,信号)
        if type(结果) is not dict or 结果.get('ok') is not True:
            错=结果.get('error') if type(结果) is dict else None
            if type(错) is dict:
                消息=错.get('message') or ''
            elif 错 is None:
                消息=''
            else:
                消息=错.message
            raise RuntimeError(消息)
        return 结果.get('value')

    def 置顶面(自身)->dict:
        '置顶菜单与行按钮共用的注入'
        def 置顶(会话号:object):
            '失败发提示'
            try:
                自身.界面.pinSession(会话号)
            except Exception:
                自身.通知({'kind':'pinFailed'})

        def 取消置顶(会话号:object):
            '失败发提示'
            try:
                自身.界面.unpinSession(会话号)
            except Exception:
                自身.通知({'kind':'unpinFailed'})

        return {'工作区':自身.工作区,'快捷控制':自身.控制,
            'pinSession':置顶,'unpinSession':取消置顶}

    def 归档面(自身)->dict:
        '归档菜单与行按钮共用的注入'
        def 归档(会话号:object):
            '走共享的归档'
            自身.归档会话(会话号)

        def 取消归档(会话号:object):
            '撤销归档。失败只记日志'
            try:
                自身.界面.unarchiveSession(会话号)
            except Exception as 原因:
                自身.上下文.日志.警告('ui-workspace: 取消归档被拒绝',原因)

        return {'工作区':自身.工作区,'快捷控制':自身.控制,
            'archiveSession':归档,'unarchiveSession':取消归档}

    def 改名面(自身)->dict:
        '菜单只提出改名'
        return {'工作区':自身.工作区,'快捷控制':自身.控制,
            'requestSessionRename':自身.控制.改名}

    def 分叉面(自身)->dict:
        '分叉。内核分叉直接成功，不再有迁移拒绝'
        def 分叉(会话号:object):
            '从这一会话分叉'
            自身.界面.forkSession(会话号)

        return {'工作区':自身.工作区,'快捷键':自身.上下文.shortcuts,
            'forkSession':分叉}

    def 会话号面(自身)->dict:
        '复制会话号'
        def 复制(会话号:object):
            '按剪贴板结果发提示'
            已复制=剪贴板工具.写剪贴板(会话号)
            自身.通知({'kind':'sessionIdCopied' if 已复制 else 'sessionIdCopyFailed'})

        return {'工作区':自身.工作区,'copySessionId':复制}

    def 固定注入(自身,面:dict)->可调用:
        '把一份稳定的注入面包成每次调用交回同一份的函数'
        def 注入(*位置参数:object)->dict:
            '交回同一份面'
            return 面

        return 注入

    def 安装快捷键(自身):
        '新建、搜索、添加、改名、分叉与归档'

        def 报告分叉失败(原因:object):
            '快捷键分叉失败'
            自身.通知({'kind':'shortcutForkFailed','reason':原因})

        上下文=自身.上下文
        导航=自身.界面
        控制=自身.控制
        归档会话=自身.归档会话

        def 登记(标识:str,标签:可调用,别名:list,码:str,修饰:list,网页修饰:list,解析:可调用):
            '桌面与网页目标用同一套键位'

            def 登记体()->object:
                '卸下时由快捷键服务拆除'
                return 上下文.shortcuts.register({
                    'id':标识,
                    'label':标签,
                    'aliases':别名,
                    'defaults':{
                        'desktop:macos':{'code':码,'modifiers':修饰},
                        'desktop:windows':{'code':码,'modifiers':修饰},
                        'desktop:linux':{'code':码,'modifiers':修饰},
                        'web:macos':{'code':码,'modifiers':网页修饰},
                        'web:windows':{'code':码,'modifiers':网页修饰},
                    },
                    'regions':['page','editable'],
                    'modals':[],
                    'resolve':解析,
                })

            上下文.副作用(登记体,'ui-workspace: '+标识)

        def 新建标签()->str:
            return '新会话'

        def 搜索标签()->str:
            return '搜索会话'

        def 添加标签()->str:
            return '添加工作区'

        def 改名标签()->str:
            return '重命名会话'

        def 分叉标签()->str:
            return '分叉会话'

        def 归档标签()->str:
            return '归档会话'

        def 解析新建()->dict:
            '不指定工作区'
            def 跑():
                '新建会话'
                导航.startSession()
            return {'status':'handled','run':跑}

        def 解析搜索()->dict:
            '搜索请求'
            return {'status':'handled','run':控制.搜索}

        def 解析添加()->dict:
            '没有目录流或目录正忙时挡住'
            if len(上下文.slots.entries(槽位_侧栏目录流))==0:
                return {'status':'blocked','reason':'目录选择器不可用'}
            if 控制.读快照().目录忙:
                return {'status':'blocked','reason':'正在选择或添加工作区'}
            return {'status':'handled','run':控制.添加}

        def 解析改名(场面:object)->dict:
            '空白会话、有模态或有面板时不改名'
            目标=快捷场面工具.主视图会话(上下文.sessions)
            if 目标 is None or 目标.get('blank') is True:
                return {'status':'blocked','reason':'请先选择一个会话'}
            if type(场面) is dict:
                模态名=场面.get('modal')
            else:
                模态名=getattr(场面,'modal',None)
            if 模态名 is not None:
                return {'status':'blocked','reason':'请先关闭打开的对话框'}
            if 上下文.layout.读活动面板标识() is not None:
                return {'status':'blocked','reason':'请先关闭打开的面板，返回会话'}
            标题=目标.get('title')
            文本=标题.strip() if type(标题) is str else ''

            def 跑改名():
                '请求改名'
                控制.改名(目标['id'],文本)

            return {'status':'handled','run':跑改名}

        def 解析分叉()->dict:
            '空白会话不能分叉'
            目标=快捷场面工具.主视图会话(上下文.sessions)
            if 目标 is None:
                return {'status':'blocked','reason':'请先选择一个会话'}
            if 目标.get('blank') is True:
                return {'status':'blocked','reason':'当前会话没有已结束的轮次'}

            def 跑分叉():
                '分叉失败按码分成不可用与普通失败'
                try:
                    导航.forkSession(目标['id'])
                except Exception as 错误:
                    if not issubclass(type(错误),BaseException):
                        错误名称=''
                    else:
                        名称值=错误.__dict__.get('name')
                        错误名称=名称值 if type(名称值) is str and 名称值!='' else type(错误).__name__
                    远程错误=错误.__dict__.get('rpcError')
                    if type(远程错误) is dict:
                        远程错误码=远程错误.get('code')
                    elif 远程错误 is None:
                        远程错误码=None
                    else:
                        远程错误码=getattr(远程错误,'code',None)
                    不可用=(错误名称=='SessionForkError'
                        and 远程错误码=='session/fork-unavailable')
                    报告分叉失败('unavailable' if 不可用 else 'failed')
                    if not 不可用:
                        上下文.日志.警告('ui-workspace: 分叉被拒绝',错误)

            return {'status':'handled','run':跑分叉}

        def 解析归档()->dict:
            '归档当前会话。运行中的会先问要不要停'
            目标=快捷场面工具.主视图会话(上下文.sessions)
            if 目标 is None:
                return {'status':'blocked','reason':'请先选择一个会话'}

            def 跑归档():
                '走共享的归档'
                归档会话(目标['id'])

            return {'status':'handled','run':跑归档}

        登记('session.new',新建标签,['new session','new chat'],
            'KeyN',['primary'],['primary','alt'],解析新建)
        登记('session.search',搜索标签,['search sessions'],
            'KeyK',['primary'],['primary','alt'],解析搜索)
        登记('workspace.add',添加标签,['add workspace','open folder'],
            'KeyO',['primary'],['primary','alt'],解析添加)
        登记('session.rename',改名标签,['rename session'],
            'KeyG',['primary','alt'],['primary','alt'],解析改名)
        登记('session.fork',分叉标签,['fork session'],
            'KeyF',['primary','alt'],['primary','shift'],解析分叉)
        登记('session.archive',归档标签,['archive session'],
            'KeyA',['primary','shift'],['primary','alt'],解析归档)

    def 浏览注入(自身)->可调用:
        '浏览区能做的事，以及共用的查看存储'
        # 改名、删除、恢复、新建，以及对话框请求
        上下文=自身.上下文
        会话=自身.会话
        工作区=自身.工作区

        def 重命名工作区(工作区号:object,标题:object)->object:
            '改工作区名'
            return 工作区.改名(工作区号,标题)

        def 删除工作区(工作区号:object)->bool:
            '删登记'
            return 工作区.删除(工作区号)

        def 取消归档一条(会话号:object):
            '搜索结果上的恢复'
            return 自身.界面.unarchiveSession(会话号)

        def 不能打开():
            '点了归档行'
            自身.通知({'kind':'archivedNotOpenable'})

        def 开始(工作区号:object=None,选项:dict|None=None):
            '新建或复用会话'
            自身.界面.startSession(工作区号,选项)

        def 创建(输入:dict)->object:
            '把目录登记成工作区'
            return 工作区.创建(输入['path'])

        def 请求工作区动作(工作区号:object,动作:str):
            '改名与删除都先过对话框'
            自身.动作请求.写({'workspaceId':工作区号,'action':动作})

        # 收成浏览区这一轮的注入面
        def 注入(*位置参数:object)->dict:
            '一份注入面'
            return {
                '存储':自身.视图存储,
                'startSession':开始,
                'open':自身.打开会话,
                'searchSessions':自身.检索会话,
                'searchResultLimit':会话.searchResultLimit,
                'requestSessionRename':自身.控制.改名,
                'notifyArchivedNotOpenable':不能打开,
                'requestWorkspaceAction':请求工作区动作,
                'renameWorkspace':重命名工作区,
                'deleteWorkspace':删除工作区,
                'unarchiveSession':取消归档一条,
                'createWorkspace':创建,
                'requestSearch':自身.控制.搜索,
                'requestAddWorkspace':自身.控制.添加,
                'closeAddWorkspace':自身.控制.关闭添加,
                'setDirectoryBusy':自身.控制.设目录忙,
                '槽位':上下文.slots,
                '目录流洞':槽位_侧栏目录流,
                '快捷控制':自身.控制,
                '快捷键':上下文.shortcuts,
                '会话面':会话,
                'uiSession':上下文.uiSession,
                '布局':上下文.layout,
                '工作区':工作区,
            }

        return 注入

    def 登记浏览区(自身):
        '浏览区与它的子洞一次声明完，再挂菜单项与行按钮'
        上下文=自身.上下文

        def 菜单项注入(*位置参数:object)->dict:
            '菜单项共用的快捷键服务'
            return {'快捷键':上下文.shortcuts}

        def 登记()->可调用:
            '浏览区与它的子洞'
            return 上下文.slots.register({
                'name':槽位_侧栏浏览区,
                'children':{
                    槽位_侧栏目录流:{'kind':'single','scope':'root'},
                    槽位_会话菜单项:{'kind':'list','scope':'root','inject':菜单项注入},
                    槽位_会话行动作:{'kind':'list','scope':'root'},
                    槽位_会话行前导:{'kind':'list','scope':'root'},
                    槽位_会话行悬停:{'kind':'list','scope':'root'},
                },
                'inject':自身.浏览注入(),
            },工作区浏览区)

        上下文.slots.inject(槽位_侧栏浏览区,登记)
        自身.登记菜单项()
        自身.登记行按钮()

    def 登记菜单项(自身):
        '菜单里的置顶、改名、分叉、归档与复制号'
        上下文=自身.上下文

        def 登记():
            '五条菜单项一次登记'
            yield 上下文.slots.register({
                'name':槽位_会话菜单项,'id':'pin','order':100,
                'inject':自身.固定注入(自身.置顶面()),
            },置顶会话菜单项)
            yield 上下文.slots.register({
                'name':槽位_会话菜单项,'id':'rename','order':200,
                'inject':自身.固定注入(自身.改名面()),
            },重命名会话菜单项)
            yield 上下文.slots.register({
                'name':槽位_会话菜单项,'id':'fork','order':300,
                'inject':自身.固定注入(自身.分叉面()),
            },分叉会话菜单项)
            yield 上下文.slots.register({
                'name':槽位_会话菜单项,'id':'archive','order':400,
                'inject':自身.固定注入(自身.归档面()),
            },归档会话菜单项)
            yield 上下文.slots.register({
                'name':槽位_会话菜单项,'id':'session-id','order':450,
                'inject':自身.固定注入(自身.会话号面()),
            },会话标识菜单项)

        上下文.slots.inject(槽位_会话菜单项,登记)

    def 登记行按钮(自身):
        '行尾的归档与置顶'
        上下文=自身.上下文

        def 登记():
            '两条行动作一次登记'
            yield 上下文.slots.register({
                'name':槽位_会话行动作,'id':'archive','order':100,
                'inject':自身.固定注入(自身.归档面()),
            },归档会话行按钮)
            yield 上下文.slots.register({
                'name':槽位_会话行动作,'id':'pin','order':200,
                'inject':自身.固定注入(自身.置顶面()),
            },置顶会话行按钮)

        上下文.slots.inject(槽位_会话行动作,登记)

    def 登记浮层(自身):
        '改名、工作区动作、停止并归档与提示都在全框浮层里'
        # 改名经会话引用，停止并归档后再给提示
        上下文=自身.上下文

        def 改名注入(*位置参数:object)->dict:
            '对话框执行改名'
            def 改名(会话号:object,标题:str):
                '经引用改标题'
                def 改(引用:object)->object:
                    '绑定上改名'
                    结果=引用.binding.session.rename(标题)
                    if type(结果) is dict and not 结果.get('ok'):
                        错=结果.get('error') or {}
                        说明=错.get('message') if type(错) is dict else str(错)
                        raise RuntimeError(说明 or '改名被拒绝')
                    return 结果

                自身.会话.using(会话号,{'source':'workspaceOperation'},改)

            return {'快捷控制':自身.控制,'settleSessionRename':自身.控制.关闭改名,
                'renameSession':改名}

        def 确认注入(*位置参数:object)->dict:
            '停止并归档对话框'
            def 停止并归档(会话号:object):
                '先停再归档，然后提示'
                自身.界面.archiveSession(会话号,{'stopActivity':True})
                自身.通知({'kind':'stoppedAndArchived','sessionId':会话号})

            return {'存储':自身.归档请求,'settleSessionArchive':自身.归档请求.清,
                'stopAndArchiveSession':停止并归档}

        def 提示注入(*位置参数:object)->dict:
            '浮层上的提示'
            def 撤销归档(会话号:object):
                '归档提示上的撤销'
                try:
                    自身.界面.unarchiveSession(会话号)
                except Exception as 原因:
                    上下文.日志.警告('ui-workspace: 撤销归档被拒绝',原因)

            def 显示已归档():
                '筛选改成显示已归档'
                自身.视图存储.设归档筛选('show')

            return {'行提示':自身.行提示,'存储':自身.视图存储,
                'undoArchive':撤销归档,'showArchived':显示已归档}

        # 工作区改名和删除，四份浮层一次登记
        def 工作区动作注入(*位置参数:object)->dict:
            '工作区改名与删除对话框'
            def 重命名(工作区号:object,标题:object)->object:
                '经注册表改名'
                return 自身.工作区.改名(工作区号,标题)

            def 删除(工作区号:object)->bool:
                '经注册表删登记'
                return 自身.工作区.删除(工作区号)

            return {'存储':自身.动作请求,'工作区':自身.工作区,
                'renameWorkspace':重命名,'deleteWorkspace':删除}

        def 登记():
            '四份浮层一次登记'
            yield 上下文.slots.register({
                'name':槽位_浮层,'id':'workspace.session-rename',
                'inject':改名注入,
            },会话改名对话框)
            yield 上下文.slots.register({
                'name':槽位_浮层,'id':'workspace.workspace-action',
                'inject':工作区动作注入,
            },工作区动作对话框)
            yield 上下文.slots.register({
                'name':槽位_浮层,'id':'workspace.session-archive',
                'inject':确认注入,
            },会话归档确认框)
            yield 上下文.slots.register({
                'name':槽位_浮层,'id':'workspace.row-toast',
                'inject':提示注入,
            },行动作提示)

        上下文.slots.inject(槽位_浮层,登记)

    def 登记挑选流(自身):
        '对话空态的工作区选择'
        上下文=自身.上下文

        def 挑选注入(*位置参数:object)->dict:
            '选择器只创建工作区。renderSlot 由上级槽的注入面提供'
            def 创建工作区(输入:dict)->object:
                '把挑到的目录登记成工作区'
                return 自身.工作区.创建(输入['path'])

            def 挑选(工作区号:object):
                '挑到一个工作区就打开它'
                自身.界面.startSession(工作区号)

            def 关闭():
                '选择器关掉'
                自身.控制.关闭添加()

            return {
                '工作区':自身.工作区,
                '槽位':上下文.slots,
                '目录流洞':槽位_英雄目录流,
                'createWorkspace':创建工作区,
                'onPick':挑选,
                'onClose':关闭,
            }

        def 登记()->可调用:
            '选择器与它的目录流洞'
            return 上下文.slots.register({
                'name':槽位_英雄工作区,
                'children':{槽位_英雄目录流:{'kind':'single','scope':'root'}},
                'inject':挑选注入,
            },工作区选择器)

        上下文.slots.inject(槽位_英雄工作区,登记)


default=工作区界面插件
