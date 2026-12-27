from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from . import (
    定义,
    存储,
    目录节点,
    文件体,
    文件标题,
    异常,
    样式_文件体,
)
from threading import Thread as 线程
from .异常 import 文件树错误
from .存储 import 文件树变了
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['侧边栏文件界面插件','定义','存储','目录节点','文件体','文件标题','异常','样式_文件体']

def 工作区文件作用域(上下文:上下文,会话标识:str)->dict:
    '会话标识收成 workspaceFiles 要的作用域'
    存活=上下文.sessions.获取(会话标识)
    头=None if 存活 is None else 存活.header
    if 头 is None:
        快照=上下文.sessionPersistence.观察(会话标识)
        头=快照['header']
    if isinstance(头,dict) and 头.get('cwd') is not None:
        根=头['cwd']
    else:
        根=上下文.sandboxPolicy.工作区根
    return {'sessionId':会话标识,'workspaceRoot':根}


class 侧边栏文件界面插件:
    '登记 files 类型和快捷键，再挂正文和标签页标题'
    依赖=['slots','sidebarRightTabs','sidebarRight','workspaceFiles','sessions','sessionPersistence','sandboxPolicy']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 登记快捷键(快捷上下文:上下文)->object:
            'shortcuts 就绪后登记工作区文件命令'
            def 登记()->object:
                '命令的可见名称用中文字面量'
                def 标签()->str:
                    '命令名称'
                    return '工作区文件'

                def 解析(面:object)->dict:
                    '没有当前会话就挡住，否则打开文件页'
                    if isinstance(面,dict):
                        元素=面['target'] if 'target' in 面 else None
                    else:
                        元素=面.target
                    目标=上下文.sidebarRight.commandTarget(元素)
                    if 目标 is None:
                        return {'status':'blocked','reason':'请先选择会话'}

                    def 跑():
                        '从当前目标打开文件页'
                        上下文.sidebarRight.openTabFromTarget('files',目标)
                    return {'status':'handled','run':跑}
                return 快捷上下文.shortcuts.register({
                    'id':'workspace.files',
                    'label':标签,
                    'aliases':['workspace files','files'],
                    'defaults':{
                        'desktop:macos':{'code':'KeyP','modifiers':['primary']},
                        'desktop:windows':{'code':'KeyP','modifiers':['primary']},
                        'desktop:linux':{'code':'KeyP','modifiers':['primary']},
                        'web:macos':{'code':'KeyP','modifiers':['primary','alt']},
                        'web:windows':{'code':'KeyP','modifiers':['primary','alt']},
                    },
                    'regions':['page','editable','terminal'],
                    'modals':[],
                    'resolve':解析,
                })
            return 快捷上下文.副作用(登记,'ui-sidebar-files: shortcut')
        上下文.inject(['shortcuts'],登记快捷键)

        def 类型名()->str:
            '页签类型名'
            return '文件'

        def 向导名()->str:
            '向导标题'
            return '工作区文件'

        def 向导说明()->str:
            '向导说明'
            return '浏览会话工作区的文件'

        def 登记类型()->object:
            '登记 files 类型。向导图标用上游文件夹页字形'
            return 上下文.sidebarRightTabs.register(
                定义.文件标识,
                'files',
                类型名,
                向导表=(
                    {
                        'id':'workspace',
                        'commandId':'workspace.files',
                        'order':10,
                        'title':向导名,
                        'description':向导说明,
                        'icon':定义.引导文件标记,
                    },
                ),
            )
        上下文.副作用(登记类型,'ui-sidebar-files: files type')

        class 文件存储:
            '这一会话的目录树与滚动状态。写入用方法，变化用 context 广播'
            def __init__(自身):
                自身.上下文=上下文
                自身.快照=存储.初值()

            def 读快照(自身)->dict:
                '当前状态。两次变化之间是同一个对象'
                return 自身.快照

            def 订(自身,监听:可调用)->object:
                '目录树变了就通知。广播不带载荷，监听直接收'
                return 自身.上下文.监听(文件树变了,监听)

            def 自动刷新(自身,标签标识:str,启用:bool):
                '记下这一标签是否自动重读'
                存储.自动刷新(自身.快照,标签标识,启用)
                自身.上下文.广播(文件树变了)

            def 启动(自身,标签标识:str,根:str):
                '根放进展开集。打开时不用再点一次'
                存储.启动(自身.快照,标签标识,根)
                自身.上下文.广播(文件树变了)

            def 加载中(自身,标签标识:str,路径:str):
                '这一级还不是就绪时标成加载中'
                存储.加载中(自身.快照,标签标识,路径)
                自身.上下文.广播(文件树变了)

            def 已加载(自身,标签标识:str,路径:str,层级:dict):
                '记下这一级的条目。原先已就绪时，裁掉消失的子目录'
                存储.已加载(自身.快照,标签标识,路径,层级)
                自身.上下文.广播(文件树变了)

            def 已失败(自身,标签标识:str,路径:str,失败:object):
                '列不出的原因。已就绪的级只叠 failure'
                存储.已失败(自身.快照,标签标识,路径,失败)
                自身.上下文.广播(文件树变了)

            def 已切换(自身,标签标识:str,路径:str):
                '展开或折叠。收起后已加载的级仍留着'
                存储.已切换(自身.快照,标签标识,路径)
                自身.上下文.广播(文件树变了)

            def 重置(自身,标签标识:str):
                '只清已加载的级，不收起目录'
                存储.重置(自身.快照,标签标识)
                自身.上下文.广播(文件树变了)

            def 遗忘(自身,标签标识:str):
                '丢掉这一标签的树'
                存储.遗忘(自身.快照,标签标识)
                自身.上下文.广播(文件树变了)

        文件存储表={}
        def 取(会话标识:str)->文件存储:
            '这一会话的目录树状态，第一次用时才建'
            if 会话标识 not in 文件存储表:
                文件存储表[会话标识]=文件存储()
            return 文件存储表[会话标识]
        def 忘掉(会话标识:str):
            '丢掉这一会话的目录树状态'
            文件存储表.pop(会话标识,None)
        def 会话拆除(派发对象:object,会话:object):
            '丢掉这一会话的目录树状态'
            忘掉(会话.id)
        上下文.监听('session/disposed',会话拆除)
        def 注入面(会话标识:str,*位置参数:object)->dict:
            '按会话绑上列举、监视和目录树'
            实例=取(会话标识)
            代次表={}
            根表={}
            def 加载(标签标识:str,路径:str)->dict|None:
                '列这一级。更新的请求则不写'
                按路径=代次表[标签标识] if 标签标识 in 代次表 else {}
                代次表[标签标识]=按路径
                代次=(按路径[路径] if 路径 in 按路径 else 0)+1
                按路径[路径]=代次
                实例.加载中(标签标识,路径)
                try:
                    值=上下文.workspaceFiles.列出目录(工作区文件作用域(上下文,会话标识),路径,None)
                    结算={'ok':True,'value':{'entries':值['entries'],'truncated':值['truncated']}}
                except Exception as 错误:
                    if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                        结算={'ok':False,'error':{'code':错误.code,'message':错误.message}}
                    else:
                        结算={'ok':False,'error':{'message':str(错误)}}
                现行=代次表[标签标识] if 标签标识 in 代次表 else None
                if 现行 is None or 现行.get(路径)!=代次:
                    return None
                if 结算['ok']:
                    实例.已加载(标签标识,路径,结算['value'])
                    return 结算['value']
                实例.已失败(标签标识,路径,结算['error'])
                return None
            def 监视本标签(路径:str):
                '观察这一目录，交出 ready 或 change'
                流=上下文.workspaceFiles.跟随变更(工作区文件作用域(上下文,会话标识),路径,None)
                try:
                    for 值 in 流:
                        yield 值['kind']
                finally:
                    关闭=getattr(流,'close',None)
                    if callable(关闭):
                        关闭()
            def 刷新(标签标识:str):
                '重读已打开的目录'
                根=根表.get(标签标识)
                if 根 is not None:
                    根.刷新树()
            def 设自动(标签标识:str,启用:bool):
                '改自动刷新，不关掉监视'
                实例.自动刷新(标签标识,启用)
                根=根表.get(标签标识)
                if 根 is not None:
                    根.设自动(启用)
            def 启动(标签标识:str,根:str):
                '播种这一标签的树并打开根目录'
                实例.启动(标签标识,根)
                def 加载路径(路径:str)->dict|None:
                    '这一标签的列举'
                    return 加载(标签标识,路径)
                def 失败路径(路径:str,错误:object):
                    '监视失败写成文件树错误'
                    if isinstance(错误,BaseException):
                        消息=错误.message if hasattr(错误,'message') else str(错误)
                    else:
                        消息=str(错误)
                    实例.已失败(标签标识,路径,文件树错误(消息))
                根表[标签标识]=目录节点.目录节点(
                    根,加载路径,监视本标签,失败路径,
                ).打开()
            def 对外加载(标签标识:str,路径:str):
                '再列一级。调用方不等待'
                线=线程(target=加载,args=(标签标识,路径),daemon=True)
                线.start()
            def 切换(标签标识:str,父路径:str,路径:str,展开表:list):
                '展开或折叠。祖先还在还原时保留意图'
                根=根表.get(标签标识)
                if 根 is None:
                    return
                父=根.查找(父路径)
                if 父 is None and 父路径 not in 展开表:
                    return
                正在折叠=路径 in 展开表
                if 正在折叠:
                    下一=[值 for 值 in 展开表 if 值!=路径]
                else:
                    下一=list(展开表)+[路径]
                根.设展开(下一)
                if 正在折叠:
                    if 父 is not None:
                        父.折叠(路径)
                else:
                    if 父 is not None:
                        父.展开(路径,下一)
                实例.已切换(标签标识,路径)
            return {
                '存储':实例,
                '会话面':上下文.sessions,
                'refresh':刷新,
                'setAutoRefresh':设自动,
                'start':启动,
                'load':对外加载,
                'toggle':切换,
            }
        def 挂正文()->object:
            '正文进带键席位'
            def 登记正文()->object:
                '登记 files 正文'
                return 上下文.slots.register({
                    'name':'sidebar.right.pane.tab',
                    'key':定义.文件标识,
                    'inject':注入面,
                    'children':{
                        'sidebar.right.tab.files.actions':{'kind':'list','scope':'session'},
                    },
                },文件体.挂上文件体)
            return 上下文.slots.inject('sidebar.right.pane.tab',登记正文)
        上下文.副作用(挂正文,'ui-sidebar-files: files tab body')
        def 挂标题()->object:
            '标签页标题进带键席位'
            def 登记标题()->object:
                '登记 files 标签页标题'
                return 上下文.slots.register({
                    'name':'sidebar.right.pane.tab.title',
                    'key':定义.文件标识,
                },文件标题.挂上文件标题)
            return 上下文.slots.inject('sidebar.right.pane.tab.title',登记标题)
        上下文.副作用(挂标题,'ui-sidebar-files: files tab title')

default=侧边栏文件界面插件
