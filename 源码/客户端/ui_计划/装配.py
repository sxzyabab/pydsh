'计划插件的装配：槽位登记、资源协议、侧栏类型、计划地址与退出命令'
from uuid import uuid4 as 随机标识#审阅窗
from urllib.parse import quote as 网址编码#百分号编码
from ..ui_基础界面组件 import 抽取Markdown纯文本#临时审阅标题
from .异常 import 计划错误
from . import 计划
from . import 计划定义
from . import 审阅预览
from . import 计划卡
from . import 计划预览
from . import 计划模式开关

__all__=[
    '插件标识','地址段编码',
    '计算失败帧','读计划流','会话地址','计划地址','退出计划模式','计划界面插件',
]

插件标识='@deepseek-ai/dsh-client-ui-plan'#槽位里的插件身份
审阅窗标识=str(随机标识())#同一页里临时审阅地址的命名空间


def 地址段编码(文本):
    '把一段路径按 URL 组件规则编码，与浏览器的 encodeURIComponent 同义'
    return 网址编码(str(文本),safe="-_.!~*'()")


def 计算失败帧(代码,消息):
    '资源协议的一帧失败。details 是协议要求的空位'
    return {'ok':False,'error':{'code':代码,'message':消息,'details':{}}}


def 读计划流(上下文,地址,选项):
    '同步逐帧读这份调用。找到就停。每步产出一帧结果'
    目标=计划.解析计划地址(地址)
    if 目标 is None:
        yield 计算失败帧('plan/invalid-address','计划地址无效')
        return
    会话引用=目标['session']
    快照=None
    for 帧 in 上下文.sessionController.follow({'address':会话引用},选项['signal']):
        if 帧['type']=='snapshot':
            快照=帧
            break
    if 快照 is None:
        yield 计算失败帧('plan/read-failed','会话历史在这份计划之前就结束了')
        return
    页码={'records':快照['records'],'hasMore':快照['hasMore']}
    while True:
        for 记录 in 页码['records']:
            计划内容=计划.已提交计划(记录['event'])
            if 计划内容 is not None and 计划内容['callId']==目标['callId']:
                yield {'ok':True,'value':计划内容}
                return
        本页记录=页码['records']
        前序=本页记录[0]['event']['seq'] if 本页记录 else None
        if not 页码['hasMore'] or 前序 is None:
            break
        try:
            页码=上下文.sessionController.page({
                'address':会话引用,
                'throughSeq':快照['cursor'],
                'beforeSeq':前序,
            },选项['signal'])
        except Exception as 错误:
            #翻页失败要变成协议帧，不能让它从生成器里穿出去
            if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                yield 计算失败帧(错误.code,错误.message)
            else:
                yield 计算失败帧('plan/read-failed',str(错误))
            return
    yield 计算失败帧('plan/not-found','未找到这份计划')


def 会话地址(上下文,会话标识):
    '子智能体会话要用父子标识拼地址'
    子会话=上下文.sessions.subagentAddress(会话标识)
    if 子会话 is None:
        return {'kind':'session','sessionId':会话标识}
    return {
        'kind':'subagent',
        'parentSessionId':子会话['parentSessionId'],
        'childSessionId':子会话['childSessionId'],
        'mode':子会话['mode'],
    }


def 计划地址(上下文,会话标识,调用标识):
    '按会话与调用拼计划资源地址'
    会话引用=会话地址(上下文,会话标识)
    if 会话引用['kind']=='session':
        段表=[会话引用['sessionId'],调用标识]
    else:
        段表=['subagent',会话引用['parentSessionId'],会话引用['childSessionId'],会话引用['mode'],调用标识]
    return 'dsh-resource://plan/'+'/'.join(地址段编码(段) for 段 in 段表)


def 退出计划模式(上下文,会话标识):
    '执行 /plan off。命令不存在时返回失败句，成功返回 None'
    智能体=上下文.agents.获取(会话标识)
    try:
        结果=上下文.commands.执行(智能体,'/plan off',[],None)
    except Exception as 错误:
        if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
            return f'{错误.message} ({错误.code})'
        return str(错误)
    if 结果.get('value') is None:
        return 'unknown command: /plan off'
    return None


class 计划界面插件:
    '登记计划模式开关、已提交计划卡、待审计划入口和侧栏里的计划正文'
    依赖=['slots','commands','agents','sessionController','sessions','uiConversation','resources','sidebarRight','sidebarRightTabs']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 登记定义():
            '登记 submitted-plan'
            return 上下文.uiConversation.events.register(计划定义.计划定义)

        上下文.副作用(登记定义,'ui-plan: conversation definition')

        def 登记资源():
            '登记 plan 协议'
            def 打开流(地址,选项):
                '把上下文与这一帧的选项一起交给帧流'
                return 读计划流(上下文,地址,选项)

            return 上下文.resources.登记({'protocol':'plan','open':打开流})

        上下文.副作用(登记资源,'ui-plan: resources')

        def 登记侧栏类型():
            '登记 plan 这种侧栏页'
            def 能否打开(地址):
                '计划地址或临时审阅地址才能开'
                return 计划.解析计划地址(地址) is not None or 审阅预览.是否审阅预览地址(地址)

            def 类型标题(地址=None):
                '类型标题。中文表原文是计划'
                return '计划'

            return 上下文.sidebarRightTabs.登记({
                'id':插件标识,
                'kind':'plan',
                'patterns':['dsh-resource://plan/**','dsh-resource://plan-review/**'],
                'priority':'builtin',
                'canOpen':能否打开,
                'title':类型标题,
            })

        上下文.副作用(登记侧栏类型,'ui-plan: sidebar type')

        def 登记回合尾():
            '登记已提交计划卡'
            def 注入(会话标识,*位置参数):
                '本会话的计划打开器与聊天快照'
                绑定=上下文.sessions.binding(会话标识)
                if 绑定 is None:
                    raise 计划错误(f'ui-plan: unknown session "{会话标识}"')
                聊天目标=上下文.uiConversation.binding(会话标识).target('chat')

                def 打开计划(调用标识):
                    '按会话和调用拼地址，再在右侧栏打开'
                    上下文.sidebarRight.打开资源(计划地址(上下文,会话标识,调用标识))

                return {
                    '聊天目标':聊天目标,
                    'openPlan':打开计划,
                }

            return 上下文.slots.register({
                'name':'conversation.chat.turnTail',
                'id':插件标识,
                'inject':注入,
            },计划卡.已提交计划卡)

        上下文.slots.inject('conversation.chat.turnTail',登记回合尾)

        def 登记审阅():
            '登记待审计划的打开器'
            def 注入(会话标识,*位置参数):
                '有调用标识就开已记录计划，否则开临时文档'
                def 打开审阅(审阅,请求键):
                    '打开这份待审计划'
                    if 审阅.get('callId') is not None:
                        上下文.sidebarRight.打开资源(计划地址(上下文,会话标识,审阅['callId']))
                        return
                    地址=f'dsh-resource://plan-review/{地址段编码(会话标识)}/{地址段编码(f"{审阅窗标识}:{请求键}")}'
                    上下文.sidebarRight.打开资源(地址,{
                        'params':{
                            'planReview':{
                                'markdown':审阅['plan'],
                                'title':抽取Markdown纯文本(审阅['plan'],{'mode':'first-line'}),
                            },
                        },
                    })

                return {'openReview':打开审阅}

            return 上下文.slots.register({
                'name':'conversation.plan-review.actions',
                'id':插件标识,
                'inject':注入,
            },计划卡.待审计划入口)

        上下文.slots.inject('conversation.plan-review.actions',登记审阅)

        def 资源注入(会话标识,*位置参数):
            '侧栏正文与标题读同一份资源的入口。地址由标签信息给'
            return {'资源':上下文.resources}

        def 登记预览():
            '登记侧栏里的计划正文'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab',
                'key':插件标识,
                'inject':资源注入,
            },计划预览.计划正文)

        上下文.slots.inject('sidebar.right.pane.tab',登记预览)

        def 登记标题():
            '登记侧栏标签上的计划标题'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab.title',
                'key':插件标识,
                'inject':资源注入,
            },计划预览.计划标签标题)

        上下文.slots.inject('sidebar.right.pane.tab.title',登记标题)

        def 登记计划开关():
            '登记输入栏上的计划模式开关'
            def 注入(会话标识,*位置参数):
                '退出计划模式，并给出这一会话的计划投影'
                面=上下文.sessions.binding(会话标识).session.projections.面('plan')

                def 退出():
                    '执行 /plan off'
                    return 退出计划模式(上下文,会话标识)

                return {
                    'exitPlanMode':退出,
                    '计划投影':面,
                }

            return 上下文.slots.register({
                'name':'conversation.input.plan',
                'inject':注入,
            },计划模式开关.计划模式开关)

        上下文.slots.inject('conversation.input.plan',登记计划开关)

default=计划界面插件

