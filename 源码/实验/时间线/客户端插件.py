'时间线的浏览器半边：侧栏页签、任务坞、工具卡、插件设置与分钟钟'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from .动作.动作 import 任务请求器
lazy from .动作.视图 import 视图存储
lazy from .外观.ui_图标 import 时间线图标
lazy from .时间.时钟 import 分钟钟
lazy from .任务.ui_任务卡 import 任务卡
lazy from .任务.ui_任务坞 import 任务坞
lazy from .面板.ui_时间线面板 import 时间线面板
lazy from .面板.ui_时间线设置 import 时间线设置
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['时间线界面插件']

class 时间线界面插件:
    '登记侧栏页、任务坞、工具卡、插件设置与分钟钟'
    依赖=[
        'slots','sidebarRightTabs','sidebarRight','configForms',
        'sessions','sessionProjections','timeline',
    ]
    可选依赖=['sessionController']#离线会话要它恢复智能体；缺了这次取不到就当没有

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记请求器、分钟钟、侧栏页、任务坞、工具卡与设置'
        上下文=自身.上下文
        视图存储实例=视图存储(上下文)
        设置表单=上下文.configForms.get('timeline-experimental')
        请求器=任务请求器(上下文,上下文.timeline)

        def 登记请求器()->可调用:
            '卸下后不再发新的对话消息'
            return 请求器.关闭
        上下文.副作用(登记请求器,'timeline: task requests')

        视图存储实例.记时(当前毫秒())

        def 登记时钟()->可调用:
            '分钟钟随插件寿命停止'
            return 分钟钟.启动(视图存储实例.记时)
        上下文.副作用(登记时钟,'timeline: minute clock')

        def 侧栏停在时间线(会话标识:str)->bool:
            '这一会话的侧栏此刻正展开着时间线页'
            栏=上下文.sidebarRight
            if 栏.读在屏()!=会话标识:
                return False
            if 栏.是否展开() is not True:
                return False
            签=栏.活动()
            return 签 is not None and 签.get('kind')=='timeline'

        def 打开时间线(会话标识:str):
            '在这一会话的侧栏里露出时间线页'
            上下文.sidebarRight.在会话打开标签(会话标识,'timeline')

        def 注入任务卡(会话标识:str,*位置参数:object)->dict:
            '点任务时先写查看状态，再露出侧栏'
            def 打开任务(树标识:str,任务标识:str|None=None):
                '查看状态与侧栏一起到位'
                视图存储实例.打开(树标识,任务标识)
                打开时间线(会话标识)
            return {'openTask':打开任务}

        def 登记任务卡()->object:
            '等工具视图槽出现再登记时间线回执卡'
            return 上下文.slots.register({
                'name':'tool.call.toolview',
                'key':'timeline_tasks',
                'inject':注入任务卡,
            },任务卡)
        上下文.slots.inject('tool.call.toolview',登记任务卡)

        def 注入任务坞(会话标识:str,*位置参数:object)->dict:
            '停靠条读投影；按下切换侧栏'

            def 切换侧栏(显示树:object=None):
                '已在时间线就收起，否则打开'
                if 显示树 is True and 侧栏停在时间线(会话标识):
                    上下文.sidebarRight.切换展开()
                    return
                打开时间线(会话标识)
            return {
                '会话面':上下文.sessions,
                '会话标识':会话标识,
                'autoOpen':上下文.timeline.配置.自动打开侧栏,
                'toggleSidebar':切换侧栏,
            }

        def 登记任务坞()->object:
            '等输入停靠槽出现再登记进度条'
            return 上下文.slots.register({
                'name':'conversation.input.dock',
                'id':'timeline',
                'order':20,
                'inject':注入任务坞,
            },任务坞)
        上下文.slots.inject('conversation.input.dock',登记任务坞)

        def 页签标题()->str:
            '页签和向导里的名字'
            return '时间线'

        def 页签说明()->str:
            '向导卡片上的一句说明'
            return '查看本会话的任务树、进度与报告'

        def 向导图标(尺寸:int=16,类名:object=None)->object:
            '向导入口的字形。类名由向导外层负责'
            return 时间线图标(尺寸)

        def 登记页签()->object:
            '登记 timeline 这种侧栏页'
            return 上下文.sidebarRightTabs.登记(
                '@deepseek-ai/dsh-timeline',
                'timeline',
                页签标题,
                优先='extension',
                向导表=(
                    {
                        'id':'timeline',
                        'order':50,
                        'title':页签标题,
                        'description':页签说明,
                        'icon':向导图标,
                    },
                ),
            )
        上下文.副作用(登记页签,'timeline: sidebar page')

        def 注入面板(会话标识:str,*位置参数:object)->dict:
            '侧栏页读投影，查看状态和分钟钟都在存储上'
            return {
                '会话面':上下文.sessions,
                '会话标识':会话标识,
                '存储':视图存储实例,
                'requests':请求器,
                'decimals':上下文.timeline.配置.进度小数,
            }

        def 登记面板()->object:
            '等右栏页槽出现再登记时间线页'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab',
                'key':'@deepseek-ai/dsh-timeline',
                'inject':注入面板,
            },时间线面板)
        上下文.slots.inject('sidebar.right.pane.tab',登记面板)

        def 注入设置(*位置参数:object)->dict:
            '插件页只画这份配置表单'
            return {'form':设置表单}

        def 登记设置()->object:
            '等插件配置槽出现再登记时间线设置'
            return 上下文.slots.register({
                'name':'plugins.bundle.config',
                'key':'@deepseek-ai/dsh-timeline',
                'inject':注入设置,
            },时间线设置)
        上下文.slots.inject('plugins.bundle.config',登记设置)

        def 命令已执行(会话标识:str,命令名:str,结果:object):
            '时间线命令成功后露出这一会话的页签'
            if 命令名!='timeline' or 结果.种类!='success':
                return
            打开时间线(会话标识)
        上下文.监听('command/executed',命令已执行)

default=时间线界面插件
