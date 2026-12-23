'计划插件的装配：槽位登记、资源协议、侧栏类型、计划地址与退出命令'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from uuid import uuid4 as 随机标识#审阅窗
from ..ui_基础界面组件 import 文本抽取器#临时审阅标题
from .异常 import 计划错误
from .计划 import 计划地址,已提交计划,待审计划
from . import 计划定义
from . import 审阅预览
from . import 计划卡
from . import 计划预览
from . import 计划模式开关
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '插件标识','计划资源工具','计划命令工具','计划界面插件',
]

插件标识='@deepseek-ai/dsh-client-ui-plan'#槽位里的插件身份
审阅窗标识=str(随机标识())#同一页里临时审阅地址的命名空间
计划键='plan'#资源协议、侧栏标签种类与会话投影共用的线上名


class 计划资源工具:
    'plan 资源协议：逐帧读一份已记录的计划，并把失败写成协议帧'

    @staticmethod
    def 成功帧(计划:已提交计划)->dict:
        '找到计划的那一帧。值按聊天节点契约转回字典，预览侧再收成对象'
        return {'ok':True,'value':计划.转字典()}

    @staticmethod
    def 失败帧(代码:str,消息:str)->dict:
        '资源协议的一帧失败。details 是协议要求的空位'
        return {'ok':False,'error':{'code':代码,'message':消息,'details':{}}}

    @staticmethod
    def 读流(上下文:上下文,地址:str,选项:dict):
        '同步逐帧读这份调用。找到就停。每步产出一帧结果'
        目标=计划地址.从文本(地址)
        if 目标 is None:
            yield 计划资源工具.失败帧('plan/invalid-address','计划地址无效')
            return
        会话引用=目标.会话.转字典()
        快照=None
        跟随请求={'address':会话引用}
        for 帧 in 上下文.sessionController.跟随会话(跟随请求,选项['signal']):
            if 帧['type']=='snapshot':
                快照=帧
                break
        if 快照 is None:
            yield 计划资源工具.失败帧('plan/read-failed','会话历史在这份计划之前就结束了')
            return
        页码={'records':快照['records'],'hasMore':快照['hasMore']}
        while True:
            for 记录 in 页码['records']:
                命中=已提交计划.从事件(记录['event'])
                if 命中 is not None and 命中.调用标识==目标.调用标识:
                    yield 计划资源工具.成功帧(命中)
                    return
            本页记录=页码['records']
            前序=本页记录[0]['event']['seq'] if 本页记录 else None
            if not 页码['hasMore'] or 前序 is None:
                break
            try:
                页码=上下文.sessionController.读取历史页({
                    'address':会话引用,
                    'throughSeq':快照['cursor'],
                    'beforeSeq':前序,
                },选项['signal'])
            except Exception as 错误:
                #翻页失败要变成协议帧，不能让它从生成器里穿出去
                if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                    yield 计划资源工具.失败帧(错误.code,错误.message)
                else:
                    yield 计划资源工具.失败帧('plan/read-failed',str(错误))
                return
        yield 计划资源工具.失败帧('plan/not-found','未找到这份计划')


class 计划命令工具:
    '计划模式开关背后的那条斜杠命令'

    @staticmethod
    def 退出(上下文:上下文,会话标识:str)->str|None:
        '执行 /plan off。命令不存在时返回失败句，成功返回 None'
        智能体=上下文.agents.获取(会话标识)
        try:
            结果=上下文.commands.执行(智能体,'/plan off',[],None)
        except Exception as 错误:
            if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                return f'{错误.message} ({错误.code})'
            return str(错误)
        if 结果 is None:
            return 'unknown command: /plan off'
        return None


class 计划界面插件:
    '登记计划模式开关、已提交计划卡、待审计划入口和侧栏里的计划正文'
    依赖=[
        'slots','commands','agents','sessionController','sessions',
        'uiConversation','resources','sidebarRight','sidebarRightTabs',
    ]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '把会话节点、资源协议、侧栏类型、回合尾、待审入口与输入栏开关挂上'
        自身.登记定义()
        自身.登记资源()
        自身.登记侧栏类型()
        自身.登记回合尾()
        自身.登记审阅()
        自身.登记预览()
        自身.登记标题()
        自身.登记计划开关()

    def 登记定义(自身)->object:
        '登记 submitted-plan'
        上下文=自身.上下文

        def 登记()->object:
            '把定义交给对话事件表'
            return 上下文.uiConversation.events.register(计划定义.计划定义)
        return 上下文.副作用(登记,'ui-plan: conversation definition')

    def 登记资源(自身)->object:
        '登记 plan 协议'
        上下文=自身.上下文

        def 打开流(地址:str,选项:dict):
            '把上下文与这一帧的选项一起交给帧流'
            return 计划资源工具.读流(上下文,地址,选项)

        def 登记()->object:
            '把提供方交给资源注册表'
            return 上下文.resources.登记({'protocol':计划键,'open':打开流})
        return 上下文.副作用(登记,'ui-plan: resources')

    def 登记侧栏类型(自身)->object:
        '登记 plan 这种侧栏页'
        上下文=自身.上下文

        def 能否打开(地址:str)->bool:
            '计划地址或临时审阅地址才能开'
            计划目标=计划地址.从文本(地址)
            return 计划目标 is not None or 审阅预览.审阅预览地址.是否临时(地址)

        def 类型标题(地址:str|None=None)->str:
            '类型标题。中文表原文是计划'
            return '计划'

        def 登记()->object:
            '把标签类型交给右侧栏'
            return 上下文.sidebarRightTabs.登记({
                'id':插件标识,
                'kind':计划键,
                'patterns':['dsh-resource://plan/**','dsh-resource://plan-review/**'],
                'priority':'builtin',
                'canOpen':能否打开,
                'title':类型标题,
            })
        return 上下文.副作用(登记,'ui-plan: sidebar type')

    def 登记回合尾(自身):
        '登记已提交计划卡'
        上下文=自身.上下文

        def 注入(会话标识:str,*位置参数:object)->dict:
            '本会话的计划打开器与聊天快照'
            绑定=上下文.sessions.binding(会话标识)
            if 绑定 is None:
                raise 计划错误(f'ui-plan: unknown session "{会话标识}"')
            聊天目标=上下文.uiConversation.binding(会话标识).target('chat')

            def 打开计划(调用标识:str):
                '按会话和调用拼地址，再在右侧栏打开'
                地址=计划地址.自会话(上下文,会话标识,调用标识).成文本()
                上下文.sidebarRight.打开资源(地址)

            return {
                '聊天目标':聊天目标,
                'openPlan':打开计划,
            }

        def 登记()->object:
            '把回合尾卡交给槽位'
            return 上下文.slots.register({
                'name':'conversation.chat.turnTail',
                'id':插件标识,
                'inject':注入,
            },计划卡.已提交计划卡)

        上下文.slots.inject('conversation.chat.turnTail',登记)

    def 登记审阅(自身):
        '登记待审计划的打开器'
        上下文=自身.上下文

        def 注入(会话标识:str,*位置参数:object)->dict:
            '有调用标识就开已记录计划，否则开临时文档'

            def 打开审阅(审阅:待审计划,请求键:str):
                '打开这份待审计划'
                if 审阅.调用标识 is not None:
                    地址=计划地址.自会话(上下文,会话标识,审阅.调用标识).成文本()
                    上下文.sidebarRight.打开资源(地址)
                    return
                临时地址=审阅预览.审阅预览地址.成文本(会话标识,f'{审阅窗标识}:{请求键}')
                上下文.sidebarRight.打开资源(临时地址,{
                    'params':{
                        'planReview':{
                            'markdown':审阅.正文,
                            'title':文本抽取器.抽取(审阅.正文,{'mode':'first-line'}),
                        },
                    },
                })

            return {'openReview':打开审阅}

        def 登记()->object:
            '把待审入口交给槽位'
            return 上下文.slots.register({
                'name':'conversation.plan-review.actions',
                'id':插件标识,
                'inject':注入,
            },计划卡.待审计划入口)

        上下文.slots.inject('conversation.plan-review.actions',登记)

    def 资源注入(自身,会话标识:str,*位置参数:object)->dict:
        '侧栏正文与标题读同一份资源的入口。地址由标签信息给'
        return {'资源':自身.上下文.resources}

    def 登记预览(自身):
        '登记侧栏里的计划正文'
        上下文=自身.上下文

        def 登记()->object:
            '把正文组件交给侧栏槽位'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab',
                'key':插件标识,
                'inject':自身.资源注入,
            },计划预览.计划正文)

        上下文.slots.inject('sidebar.right.pane.tab',登记)

    def 登记标题(自身):
        '登记侧栏标签上的计划标题'
        上下文=自身.上下文

        def 登记()->object:
            '把标题组件交给侧栏标题槽位'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab.title',
                'key':插件标识,
                'inject':自身.资源注入,
            },计划预览.计划标签标题)

        上下文.slots.inject('sidebar.right.pane.tab.title',登记)

    def 登记计划开关(自身):
        '登记输入栏上的计划模式开关'
        上下文=自身.上下文

        def 注入(会话标识:str,*位置参数:object)->dict:
            '退出计划模式，并给出这一会话的计划投影'
            面=上下文.sessions.binding(会话标识).session.projections.面(计划键)

            def 退出()->str|None:
                '执行 /plan off'
                return 计划命令工具.退出(上下文,会话标识)

            return {
                'exitPlanMode':退出,
                '计划投影':面,
            }

        def 登记()->object:
            '把开关交给输入栏槽位'
            return 上下文.slots.register({
                'name':'conversation.input.plan',
                'inject':注入,
            },计划模式开关.计划模式开关)

        上下文.slots.inject('conversation.input.plan',登记)


default=计划界面插件
