'工作区命令的登记，以及命令与浏览区共用的打开请求'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from .异常 import 错误名,远程码
from .约定 import 槽位_侧栏目录流
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话存储
    from .导航 import 工作区界面服务

__all__=['工作区快捷状态','工作区快捷控制','安装工作区快捷键','快捷控制变了']

快捷控制变了='workspace/shortcuts-changed'#工作区快捷控制每次写入后广播


@数据类
class 工作区快捷状态:
    '命令和浏览区共用的打开请求。搜索只增，添加在目录忙时不响'
    搜索请求:int=0#搜索请求次数
    添加请求:bool=False#要打开添加
    目录忙:bool=False#目录交互进行中
    改名目标:object=None#要改名的会话


class 工作区快捷控制:
    '打开请求与目录忙的写入。变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '初始没有请求，目录不忙'
        自身.上下文=上下文
        自身.状态=工作区快捷状态()

    def 读快照(自身)->工作区快捷状态:
        '当前请求。两次变化之间是同一个对象'
        return 自身.状态

    def 搜索(自身):
        '再请求一次搜索'
        自身.状态.搜索请求=自身.状态.搜索请求+1
        自身.上下文.广播(快捷控制变了)

    def 添加(自身):
        '目录不忙时请求添加工作区'
        if 自身.状态.目录忙:
            return
        自身.状态.添加请求=True
        自身.上下文.广播(快捷控制变了)

    def 关闭添加(自身):
        '用掉添加请求'
        自身.状态.添加请求=False
        自身.上下文.广播(快捷控制变了)

    def 设目录忙(自身,忙:bool):
        '目录交互是否占着表面。同一状态不重复广播，否则首画时的上报会回环刷新'
        if 自身.状态.目录忙 is 忙:
            return
        自身.状态.目录忙=忙
        自身.上下文.广播(快捷控制变了)

    def 改名(自身,会话号:object,当前标题:str):
        '打开改名，带上当前标题'
        自身.状态.改名目标={'sessionId':会话号,'currentTitle':当前标题}
        自身.上下文.广播(快捷控制变了)

    def 关闭改名(自身):
        '用掉改名请求'
        自身.状态.改名目标=None
        自身.上下文.广播(快捷控制变了)


def 主视图会话(会话面:会话存储)->dict|None:
    '主视图留着的那一条会话'
    for 行 in 会话面.list.取快照()['byId'].values():
        保留=行.get('retainedBy') or {}
        主=保留.get('mainView')
        if 主 is not None and 主>0:
            return 行
    return None


def 场面模态(场面:object)->object:
    '快捷键场面里的模态名。dict 与对象两种都读'
    if type(场面) is dict:
        return 场面.get('modal')
    return getattr(场面,'modal',None)


def 解析新建(导航:工作区界面服务)->可调用:
    '直接新建'
    def 解析()->dict:
        '不指定工作区'
        def 跑():
            '新建会话'
            导航.startSession()
        return {'status':'handled','run':跑}
    return 解析


def 解析搜索(控制:工作区快捷控制)->可调用:
    '打开浏览区搜索'
    def 解析()->dict:
        '搜索请求'
        return {'status':'handled','run':控制.搜索}
    return 解析


def 解析添加(上下文:上下文,控制:工作区快捷控制)->可调用:
    '没有目录流或目录正忙时挡住'
    def 解析()->dict:
        '解析添加命令'
        if len(上下文.slots.entries(槽位_侧栏目录流))==0:
            return {'status':'blocked','reason':'目录选择器不可用'}
        if 控制.读快照().目录忙:
            return {'status':'blocked','reason':'正在选择或添加工作区'}
        return {'status':'handled','run':控制.添加}
    return 解析


def 解析改名(上下文:上下文,控制:工作区快捷控制)->可调用:
    '空白会话、有模态或有面板时不改名'
    def 解析(场面:object)->dict:
        '解析改名命令'
        目标=主视图会话(上下文.sessions)
        if 目标 is None or 目标.get('blank') is True:
            return {'status':'blocked','reason':'请先选择一个会话'}
        if 场面模态(场面) is not None:
            return {'status':'blocked','reason':'请先关闭打开的对话框'}
        if 上下文.layout.读活动面板标识() is not None:
            return {'status':'blocked','reason':'请先关闭打开的面板，返回会话'}
        标题=目标.get('title')
        文本=标题.strip() if type(标题) is str else ''

        def 跑():
            '请求改名'
            控制.改名(目标['id'],文本)

        return {'status':'handled','run':跑}
    return 解析


def 解析分叉(上下文:上下文,导航:工作区界面服务,报告分叉失败:可调用)->可调用:
    '空白会话不能分叉'
    def 解析()->dict:
        '解析分叉命令'
        目标=主视图会话(上下文.sessions)
        if 目标 is None:
            return {'status':'blocked','reason':'请先选择一个会话'}
        if 目标.get('blank') is True:
            return {'status':'blocked','reason':'当前会话没有已结束的轮次'}

        def 跑():
            '分叉失败按码分成不可用与普通失败'
            try:
                导航.forkSession(目标['id'])
            except Exception as 错误:
                不可用=(错误名(错误)=='SessionForkError'
                    and 远程码(错误)=='session/fork-unavailable')
                报告分叉失败('unavailable' if 不可用 else 'failed')
                if not 不可用:
                    上下文.日志.警告('ui-workspace: 分叉被拒绝',错误)

        return {'status':'handled','run':跑}
    return 解析


def 解析归档(上下文:上下文,归档会话:可调用)->可调用:
    '归档当前会话。运行中的会先问要不要停'
    def 解析()->dict:
        '解析归档命令'
        目标=主视图会话(上下文.sessions)
        if 目标 is None:
            return {'status':'blocked','reason':'请先选择一个会话'}

        def 跑():
            '走共享的归档'
            归档会话(目标['id'])

        return {'status':'handled','run':跑}
    return 解析


def 安装工作区快捷键(上下文:上下文,导航:工作区界面服务,控制:工作区快捷控制,归档会话:可调用,报告分叉失败:可调用):
    '登记新建、搜索、添加、改名、分叉与归档'
    # 桌面与网页登记同一套键位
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

    # 六条命令的标签，再按键位登记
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

    添加解析=解析添加(上下文,控制)
    改名命令解析=解析改名(上下文,控制)
    分叉命令解析=解析分叉(上下文,导航,报告分叉失败)
    归档命令解析=解析归档(上下文,归档会话)
    登记('session.new',新建标签,['new session','new chat'],
        'KeyN',['primary'],['primary','alt'],解析新建(导航))
    登记('session.search',搜索标签,['search sessions'],
        'KeyK',['primary'],['primary','alt'],解析搜索(控制))
    登记('workspace.add',添加标签,['add workspace','open folder'],
        'KeyO',['primary'],['primary','alt'],添加解析)
    登记('session.rename',改名标签,['rename session'],
        'KeyG',['primary','alt'],['primary','alt'],改名命令解析)
    登记('session.fork',分叉标签,['fork session'],
        'KeyF',['primary','alt'],['primary','shift'],分叉命令解析)
    登记('session.archive',归档标签,['archive session'],
        'KeyA',['primary','shift'],['primary','alt'],归档命令解析)
