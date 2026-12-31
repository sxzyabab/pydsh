'插件的装配：存储、常驻订阅、槽位登记与创造模式入口'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 会话读取
lazy from . import 名册状态
lazy from . import 选择状态
lazy from . import 分区状态
lazy from . import 预设名册
lazy from . import 预设选择钮
lazy from . import 页眉标签
lazy from . import 设置分区
lazy from . import 预设组装
lazy from . import 内置帮助
lazy from . import 创造模式入口
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .名册状态 import 名册存储
    from .选择状态 import 选择存储
    from .分区状态 import 分区存储

__all__=[
    '插件标识','编码工具工具','智能体预设界面插件',
]

插件标识='@deepseek-ai/dsh-client-ui-agent-preset'


class 编码工具工具:
    '编码工具偏好的当前值'

    @staticmethod
    def 读编码工具(上下文:上下文)->bool:
        '只有明确的 false 算关闭'
        工具设置=上下文.configForms.get('ui-settings')
        取值=工具设置.已接受值()
        if isinstance(取值,dict) and 取值.get('enabled') is False:
            return False
        return True


class 智能体预设界面插件:
    '建存储、接订阅、读名册、换默认，再登记槽位'
    依赖=['slots','sessions','agents','agentPresets','configForms','uiWorkspace']
    可选依赖=['settings']#写默认预设要设置服务；缺了只回一条说明

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '建存储、接订阅、读名册、换默认，再登记槽位'
        上下文=自身.上下文
        选择=选择状态.选择存储(上下文)
        名册=名册状态.名册存储(上下文,选择.同步默认预设)
        分区=分区状态.分区存储(上下文)
        名册.设编码工具(编码工具工具.读编码工具(上下文))

        def 推当前会话():
            '把主视图那一场的事实推给选择存储。blank 标记在这里读'
            会话表=上下文.sessions.list.取快照()['byId']
            摘要=None
            for 会话 in 会话表.values():
                保留=会话.get('retainedBy')
                主视图次数=0
                if isinstance(保留,dict) and 保留.get('mainView') is not None:
                    主视图次数=保留['mainView']
                if 主视图次数>0:
                    摘要=会话
                    break
            if 摘要 is None:
                选择.设主视图会话('','',False)
                return
            选择.设主视图会话(
                摘要['id'],会话读取.会话读取工具.会话预设(摘要),摘要.get('blank') is True)

        def 会话列表变了():
            '会话出现、换代或开始之后，暂存才有机会落到空白会话上'
            推当前会话()
            选择.写入暂存()

        def 编码工具变了():
            '关掉后默认预设可能要改回标准'
            名册.设编码工具(编码工具工具.读编码工具(上下文))
            名册.刷新名册()
            名册.换默认预设()

        def 设置文档变了(命名空间名:object,*_位置参数:object):
            '只认这份预设设置。别处的设置变更不惊动名册'
            if 命名空间名!=预设名册.设置命名空间:
                return
            名册.刷新名册()
            名册.换默认预设()

        def 重连了(*_位置参数:object):
            '重连后宿主可能换了名册与主视图'
            名册.刷新名册()
            名册.换默认预设()
            推当前会话()

        def 订阅寿命()->可调用:
            '把这些订阅挂到插件纤程上'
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

        名册.刷新名册()
        名册.换默认预设()

        def 进入创造模式():
            '暂存之后让工作区开一场落在创造模式上的会话'
            选择.暂存预设('cordis',True)
            上下文.uiWorkspace.startSession(None,{
                'clearPreviousDraft':False,'agentPreset':'cordis',
            })

        def 选择按钮注入(会话标识:object=None,*位置参数:object)->dict:
            '选择按钮的读取、订阅与动作。读口读整份，按会话的切片由组件在 Python 侧算'
            return {
                '选择存储':选择,
                '名册存储':名册,
                '会话面':上下文.sessions,
                '选定预设':选择.选定预设,
                '确认介绍':选择.确认介绍,
                '清除拒绝':选择.清除拒绝,
            }

        def 标签注入(*位置参数:object)->dict:
            '标签只读名册与会话表'
            return {
                '名册存储':名册,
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

        def 导航名()->str:
            '设置分区标题'
            return 'Agent 预设'

        def 分区注入(*位置参数:object)->dict:
            '设置分区的读取、订阅与动作'
            return {
                '名册存储':名册,
                '分区存储':分区,
                '设为默认':名册.设为默认,
                '打开查看':分区.打开查看,
                '打开帮助':分区.打开帮助,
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

        def 查看器注入(*位置参数:object)->dict:
            '查看器只读分区快照与名册快照'
            return {
                '分区存储':分区,
                '名册存储':名册,
                '关闭查看':分区.关闭查看,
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
                '分区存储':分区,
                '名册存储':名册,
                '换帮助页':分区.换帮助页,
                '关闭帮助':分区.关闭帮助,
            }

        def 登记帮助()->object:
            '设置对话框标题栏上的帮助'
            return 上下文.slots.register({
                'name':'settings.action',
                'id':'agent-preset-help',
                'inject':帮助注入,
            },内置帮助.预设帮助)
        上下文.slots.inject('settings.action',登记帮助)

        def 创建注入(*位置参数:object)->dict:
            '名册的读取、订阅与创造模式'
            return {
                '名册存储':名册,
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

default=智能体预设界面插件
