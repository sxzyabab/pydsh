'插件的装配：存储、常驻订阅、槽位登记与创造模式入口'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from . import 会话读取
from . import 名册状态
from . import 选择状态
from . import 分区状态
from . import 预设名册
from . import 预设选择钮
from . import 页眉标签
from . import 设置分区
from . import 预设组装
from . import 内置帮助
from . import 创造模式入口
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .名册状态 import 名册存储
    from .选择状态 import 选择存储
    from .分区状态 import 分区存储
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .名册状态 import 名册存储
    from .选择状态 import 选择存储
    from .分区状态 import 分区存储

__all__=[
    '插件标识','智能体预设界面插件',
    '读编码工具','进入创造模式','挂订阅','挂新会话面','挂设置面',
    '挂创建入口','挂槽位',
]

插件标识='@deepseek-ai/dsh-client-ui-agent-preset'


def 读编码工具(上下文:上下文)->bool:
    '编码工具偏好的当前值。只有明确的 false 算关闭'
    工具设置=上下文.configForms.get('ui-settings')
    取值=工具设置.已接受值()
    if isinstance(取值,dict) and 取值.get('enabled') is False:
        return False
    return True


def 进入创造模式(上下文:上下文,选择存储:选择存储)->可调用:
    '暂存 cordis 预设一次介绍，再开一场空白会话'
    def 进入():
        '暂存之后让工作区开一场落在创造模式上的会话'
        选择存储.暂存预设('cordis',True)
        上下文.uiWorkspace.startSession(None,{
            'clearPreviousDraft':False,'agentPreset':'cordis',
        })
    return 进入


def 挂订阅(上下文:上下文,名册存储:名册存储,选择存储:选择存储):
    '会话列表、编码工具偏好、设置文档与重连都接到存储上，并在最后用 会话读取.主视图会话 推一次当前会话'
    def 推当前会话():
        '把主视图那一场的事实推给选择存储。blank 标记在这里读，主视图循环只在 会话读取 一处'
        摘要=会话读取.主视图会话(上下文.sessions.list.取快照()['byId'])
        if 摘要 is None:
            选择存储.设主视图会话('','',False)
            return
        选择存储.设主视图会话(
            摘要['id'],会话读取.会话预设(摘要),摘要.get('blank') is True)

    def 会话列表变了():
        '会话出现、换代或开始之后，暂存才有机会落到空白会话上'
        推当前会话()
        选择存储.写入暂存()

    def 编码工具变了():
        '关掉后默认预设可能要改回标准'
        名册存储.设编码工具(读编码工具(上下文))
        名册存储.刷新名册()
        名册存储.换默认预设()

    def 设置文档变了(命名空间名:object,*_位置参数:object):
        '只认这份预设设置。别处的设置变更不惊动名册'
        if 命名空间名!=预设名册.设置命名空间:
            return
        名册存储.刷新名册()
        名册存储.换默认预设()

    #重连后名册、默认预设和主视图一起重读
    def 重连了(*_位置参数:object):
        '重连后宿主可能换了名册与主视图'
        名册存储.刷新名册()
        名册存储.换默认预设()
        推当前会话()

    def 订阅寿命()->可调用:
        '把这些订阅挂到插件纤程上'
        工具设置=上下文.configForms.get('ui-settings')
        拆除列=[
            上下文.configForms.订变化(编码工具变了),
            上下文.sessions.list.订(会话列表变了),
            上下文.监听('settings/document-updated',设置文档变了),
            上下文.监听('connection/reset',重连了),
        ]

        def 退订全部():
            '逐个退订'
            for 退订 in 拆除列:
                退订()
        return 退订全部
    上下文.副作用(订阅寿命,'ui-agent-preset: subscriptions')
    推当前会话()


def 挂新会话面(上下文:上下文,名册存储:名册存储,选择存储:选择存储):
    '登记 conversation.hero.agentPreset 上的选择钮与 conversation.session.header.actions 里的标签'
    def 选择按钮注入(会话标识:object=None,*位置参数:object)->dict:
        '选择按钮的读取、订阅与动作。读口读整份，按会话的切片由组件在 Python 侧算'
        return {
            '选择存储':选择存储,
            '名册存储':名册存储,
            '会话面':上下文.sessions,
            '选定预设':选择存储.选定预设,
            '确认介绍':选择存储.确认介绍,
            '清除拒绝':选择存储.清除拒绝,
        }

    def 标签注入(*位置参数:object)->dict:
        '标签只读名册与会话表'
        return {
            '名册存储':名册存储,
            '会话面':上下文.sessions,
        }

    def 登记选择按钮()->object:
        '新会话画面上的选择钮'
        return 上下文.slots.register({
            'name':'conversation.hero.agentPreset',
            'inject':选择按钮注入,
     },预设选择钮.预设选择按钮)
    上下文.slots.inject('conversation.hero.agentPreset',登记选择按钮)

    def 登记标签()->object:
        '页眉上的只读标签'
        return 上下文.slots.register({
            'name':'conversation.session.header.actions',
            'id':'agent-preset',
            'order':-10,
            'inject':标签注入,
        },页眉标签.预设标签)
    上下文.slots.inject('conversation.session.header.actions',登记标签)


def 挂设置面(上下文:上下文,名册存储:名册存储,分区存储:分区存储,进入创造模式:可调用):
    '登记 settings.section 的预设分区，以及 settings.action 上的查看器与帮助。四个注入面都给成对的读订与动作'
    def 导航名()->str:
        '设置分区标题'
        return 'Agent 预设'

    def 分区注入(*位置参数:object)->dict:
        '设置分区的读取、订阅与动作'
        return {
            '名册存储':名册存储,
            '分区存储':分区存储,
            '设为默认':名册存储.设为默认,
            '打开查看':分区存储.打开查看,
            '打开帮助':分区存储.打开帮助,
            '进入创造模式':进入创造模式,
        }

    def 登记分区()->object:
        '排在模型后面'
        return 上下文.slots.register({
            'name':'settings.section',
            'id':'agent-presets',
            'order':20,
            'label':导航名,
            'inject':分区注入,
        },设置分区.预设分区)
    上下文.slots.inject('settings.section',登记分区)

    #查看器和帮助挂在标题栏动作上。注入只交存储，快照由组件自己读
    def 查看器注入(*位置参数:object)->dict:
        '查看器只读分区快照与名册快照'
        return {
            '分区存储':分区存储,
            '名册存储':名册存储,
            '关闭查看':分区存储.关闭查看,
        }

    def 登记查看器()->object:
        '设置对话框标题栏上的组装查看器'
        return 上下文.slots.register({
            'name':'settings.action',
            'id':'agent-preset-viewer',
            'inject':查看器注入,
        },预设组装.预设查看器)
    上下文.slots.inject('settings.action',登记查看器)

    def 帮助注入(*位置参数:object)->dict:
        '帮助读分区快照与名册快照'
        return {
            '分区存储':分区存储,
            '名册存储':名册存储,
            '换帮助页':分区存储.换帮助页,
            '关闭帮助':分区存储.关闭帮助,
        }

    def 登记帮助()->object:
        '设置对话框标题栏上的帮助'
        return 上下文.slots.register({
            'name':'settings.action',
            'id':'agent-preset-help',
            'inject':帮助注入,
        },内置帮助.预设帮助)
    上下文.slots.inject('settings.action',登记帮助)


def 挂创建入口(上下文:上下文,名册存储:名册存储,进入创造模式:可调用):
    '登记 plugins.add.actions 里的创造模式一行'
    def 创建注入(*位置参数:object)->dict:
        '名册的读取、订阅与创造模式'
        return {
            '名册存储':名册存储,
            '进入创造模式':进入创造模式,
        }

    def 登记创建()->object:
        '添加插件菜单里的一行'
        return 上下文.slots.register({
            'name':'plugins.add.actions',
            'id':'create-plugin',
            'inject':创建注入,
        },创造模式入口.创建插件菜单项)
    上下文.slots.inject('plugins.add.actions',登记创建)


def 挂槽位(上下文:上下文,名册存储:名册存储,选择存储:选择存储,分区存储:分区存储,进入创造模式:可调用):
    '新会话面、设置面与创建入口各自登记到槽'
    挂新会话面(上下文,名册存储,选择存储)
    挂设置面(上下文,名册存储,分区存储,进入创造模式)
    挂创建入口(上下文,名册存储,进入创造模式)


class 智能体预设界面插件:
    '建存储、接订阅、读名册、换默认，再登记槽位'
    依赖=['slots','sessions','agents','agentPresets','configForms','uiWorkspace']
    可选依赖=['settings']#写默认预设要设置服务；缺了只回一条说明

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        选择=选择状态.选择存储(上下文)
        名册=名册状态.名册存储(上下文,选择.同步默认预设)
        分区=分区状态.分区存储(上下文)
        名册.设编码工具(读编码工具(上下文))
        挂订阅(上下文,名册,选择)
        名册.刷新名册()
        名册.换默认预设()
        进入=进入创造模式(上下文,选择)
        挂槽位(上下文,名册,选择,分区,进入)

default=智能体预设界面插件
