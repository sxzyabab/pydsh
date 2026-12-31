'''机器人页的浏览器半边：侧栏入口、主栏页面与即时通讯组合包详情上的摘要
连接器只当数据源读，本包不改它；数据全部来自 绑定控制器
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,p,span
lazy from ...客户端.ui_基础界面组件 import 按钮,按钮所有样式
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .绑定页 import 机器人页
lazy from .控制器 import 绑定控制器,绑定状态变了
lazy from .剪贴板 import 剪贴板工具
lazy from .图标 import 绑定入口图标
lazy from .选择 import 选择工具
lazy from .数据 import 快照加载中,快照就绪,快照读取失败
lazy from .样式_绑定页 import 样式模块,所有样式 as 页样式表
lazy from .异常 import 即时通讯绑定界面错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['即时通讯绑定界面插件']

所有样式=(*页样式表,*按钮所有样式)

面板标识='im-bots'#侧栏入口与主栏页面共用的身份
组合包名='@deepseek-ai/dsh-im-bundle'#插件页上即时通讯组合包的详情键


class 摘要页(组件):
    '即时通讯组合包详情上的一段：机器人数与打开页面的按钮'
    __样式表__=所有样式
    必需份额=('控制器','打开页面')
    __监听事件__=(绑定状态变了,)

    def 渲染(自身)->object:
        '一段标题、机器人数与说明。快照还没到时不写数'
        快照=自身.属性['控制器'].读快照()
        阶段=快照.阶段
        if not isinstance(阶段,(快照加载中,快照就绪,快照读取失败)):
            raise 即时通讯绑定界面错误('无法识别的快照阶段：'+type(阶段).__name__)
        头子=[span({'class':'摘要标题','data-dsh-css':样式模块},'机器人')]
        if isinstance(阶段,快照就绪):
            头子.append(span({'class':'摘要数','data-dsh-css':样式模块},
                '机器人：'+str(len(快照.机器人))))
        return div({'class':'摘要','data-dsh-css':样式模块},
            div({'class':'摘要头','data-dsh-css':样式模块},*头子),
            div({'class':'摘要行','data-dsh-css':样式模块},
                p({'class':'摘要文','data-dsh-css':样式模块},'在侧栏的机器人页面中添加和管理机器人'),
                按钮('打开机器人',变体='outline',尺寸='sm',按下=自身.属性['打开页面'])))


class 即时通讯绑定界面插件:
    '登记机器人页、侧栏入口与组合包摘要，并跟随连接器的变化'
    依赖=['slots','imConnector','layout']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值
        自身.控制器=None

    def 初始化(自身):
        '建控制器并挂上三处登记'
        上下文=自身.上下文
        自身.控制器=绑定控制器(上下文,上下文.imConnector)
        自身.控制器.开始()

        def 拆控制器()->可调用:
            '插件卸下时停跟随'
            def 拆():
                '拆掉控制器'
                自身.控制器.拆除()
            return 拆
        上下文.副作用(拆控制器,'im-connector-bind: controller lifetime')

        def 工作区列()->tuple:
            '工作目录挑选用的工作区'
            return 选择工具.读工作区(上下文)

        def 候选名单()->object:
            '预设与服务商模型名录'
            return 选择工具.读选择(上下文)

        def 注入页面(*位置参数:object)->dict:
            '页面要的控制器与几份读法'
            return {
                '控制器':自身.控制器,
                '读工作区':工作区列,
                '读选择':候选名单,
                '打开外链':剪贴板工具.打开外链,
                '复制文本':剪贴板工具.复制文本,
            }

        def 挂页面()->object:
            '主栏机器人页'
            def 标签()->str:
                '面板名'
                return '机器人'
            return 上下文.slots.register({
                'name':'main',
                'key':面板标识,
                'inject':注入页面,
            },机器人页)
        上下文.slots.inject('main',挂页面)

        def 挂入口()->object:
            '侧栏面板入口'
            def 标签()->str:
                '侧栏上的名字'
                return '机器人'
            return 上下文.slots.register({
                'name':'sidebar.panellist',
                'id':面板标识,
                'order':20,
                'label':标签,
            },绑定入口图标)
        上下文.slots.inject('sidebar.panellist',挂入口)

        def 挂摘要()->object:
            '即时通讯组合包详情上的摘要'
            def 打开页面():
                '选中机器人页'
                上下文.layout.选择主面板(面板标识)

            def 注入摘要(*位置参数:object)->dict:
                '控制器与打开页面的动作'
                return {'控制器':自身.控制器,'打开页面':打开页面}
            return 上下文.slots.register({
                'name':'plugins.bundle.config',
                'key':组合包名,
                'inject':注入摘要,
            },摘要页)
        上下文.slots.inject('plugins.bundle.config',挂摘要)


default=即时通讯绑定界面插件
