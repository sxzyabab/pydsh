'窗框左上的打开侧栏与新建会话，两个图标按钮合成一行'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,元素
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 描边图标工具,悬停提示,锚名工具
lazy from ..ui_通用设置 import 快捷键变了
lazy from .侧栏规格 import 快捷键项,新聊路径,左栏路径
lazy from .样式_头部前置控件 import 样式模块,所有样式

__all__=['头部前置控件','头部规格']


@数据类(frozen=True)
class 头部规格:
    '窗框左上两颗按钮要读的快捷键。目录里没有那一行时是空项'
    打开快捷键:快捷键项=快捷键项()
    新建快捷键:快捷键项=快捷键项()

    @classmethod
    def 从目录(类,行表:list|tuple)->头部规格:
        '目录里只取打开侧栏与新建会话两行'
        return 类(
            打开快捷键=快捷键项.从目录(行表,'sidebar.left.toggle'),
            新建快捷键=快捷键项.从目录(行表,'session.new'),
        )


class 头部前置控件(组件):
    '窗框左上的打开侧栏和新建会话。框只在侧栏完全藏起时挂上这个席位'
    __样式表__=所有样式
    必需份额=('快捷键','toggleSidebar','startSession')
    __监听事件__=(快捷键变了,)#快捷键目录变了就重算无障碍串与提示文案

    def __init__(自身,属性:dict):
        '只存份额与两个锚名'
        super().__init__(属性)
        #锚名一次算定：按钮与气泡必须写同一个字符串
        自身.打开锚名=锚名工具.新锚名('头部打开')
        自身.新建锚名=锚名工具.新锚名('头部新建')
        自身.悬停键=None#这一轮指针停在哪个按钮上，决定哪条提示打开

    def 读规格(自身)->头部规格:
        '快捷键目录每轮重读。目录是服务快照，换过才换内容'
        return 头部规格.从目录(自身.属性['快捷键'].读目录())

    def 悬停(自身,悬停键名:str|None):
        '指针进来或出去。只有键变了才刷新'
        if 自身.悬停键==悬停键名:
            return
        自身.悬停键=悬停键名
        自身.刷新()

    def 子组件(自身)->tuple:
        '两颗按钮各带一条说明'
        规格=自身.读规格()
        return (
            ('打开提示',悬停提示,{
                '锚名':自身.打开锚名,
                '标签':'打开侧边栏',
                '快捷键':规格.打开快捷键.键列,
                '方位':'right',
                '打开':自身.悬停键=='打开',
            }),
            ('新建提示',悬停提示,{
                '锚名':自身.新建锚名,
                '标签':'新建会话',
                '快捷键':规格.新建快捷键.键列,
                '方位':'right',
                '打开':自身.悬停键=='新建',
            }),
        )

    def 渲染(自身)->元素:
        '两个图标按钮与它们的说明。动作读活份额'
        规格=自身.读规格()
        打开属性={
            'class':'iconButton',
            'type':'button',
            'aria-label':'打开侧边栏',
            'data-dsh-css':样式模块,
            'data-head-btn':'open',
            'aria-keyshortcuts':规格.打开快捷键.无障碍,
            '被点击时':自身.点击_切换按钮,
            '指针进入时':自身.进入打开,
            '指针离开时':自身.离开,
        }
        新建属性={
            'class':'iconButton',
            'type':'button',
            'aria-label':'新建会话',
            'data-dsh-css':样式模块,
            'data-head-btn':'new',
            'aria-keyshortcuts':规格.新建快捷键.无障碍,
            '被点击时':自身.点击_新建按钮,
            '指针进入时':自身.进入新建按钮,
            '指针离开时':自身.离开,
        }
        return div({'class':'controls','data-dsh-css':样式模块},
            button(打开属性,描边图标工具.描边图标({'size':16},'0 0 16 16',左栏路径),
                样式={'anchor-name':自身.打开锚名}),
            button(新建属性,描边图标工具.描边图标({'size':16},'0 0 16 16',新聊路径),
                样式={'anchor-name':自身.新建锚名}),
            自身.取坑('打开提示'),
            自身.取坑('新建提示'),
        )

    def 进入打开(自身,事件:object=None):
        '指针停在打开钮上'
        自身.悬停('打开')

    def 进入新建按钮(自身,事件:object=None):
        '指针停在新会话钮上'
        自身.悬停('新建')

    def 离开(自身,事件:object=None):
        '指针离开按钮'
        自身.悬停(None)

    def 点击_切换按钮(自身,事件:object=None):
        '打开侧栏'
        自身.属性['toggleSidebar']()

    def 点击_新建按钮(自身,事件:object=None):
        '开始新会话'
        自身.属性['startSession']()
