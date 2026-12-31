'常驻会话页眉：全局前导槽，以及有会话时的标题行'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,header
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_渲染器 import 页面节点工具
lazy from ..约定.快照 import 会话阶段工具
lazy from .样式_会话根 import 样式模块,所有样式

__all__=['会话报头','报头规格','报头规格工具','所有样式']

会话变了='session/view-invalidated'#界面会话广播
对话变了='conversation/session-changed'#对话绑定广播


@数据类(frozen=True)
class 报头规格:
    '无会话只留空标题行。空白时类名加 headerBlank。'
    会话标识:object
    空白:bool
    类名:str


class 报头规格工具:
    '页眉报头的份额读取'

    @staticmethod
    def 读规格(属性:dict)->报头规格:
        '''份额只在这里读一次。
        会话或对话缺席时按空白；
        会话快照没有 blank 键时也按不空白。'''
        会话标识=属性['sessionId'] if 'sessionId' in 属性 else None
        会话源=属性.get('会话')
        会话=None if 会话源 is None else 会话源.读快照()
        对话源=属性.get('对话绑定')
        对话=None if 对话源 is None else 对话源.读快照()
        空白=会话 is None or 对话 is None
        if 空白 is not True and 会话.还是空白:
            if 会话阶段工具.会话阶段(会话,对话)=='blank':
                空白=True
        类名='header'
        if 空白 is True:
            类名=类名+' headerBlank'
        if 会话标识 is None:
            类名=类名+' headerSessionless'
        return 报头规格(会话标识=会话标识,空白=空白,类名=类名)


class 会话报头(组件):
    '无会话用空标题行撑住高度。有会话才放入会话页眉。'
    __样式表__=所有样式
    必需份额=('renderSlot',)
    __监听事件__=(会话变了,对话变了)#会话或对话快照变了就换自己这一棵

    def 渲染(自身)->object:
        '前导槽固定，标题行按有没有会话换内容'
        规格=报头规格工具.读规格(自身.属性)
        标题节点=()
        if 规格.会话标识 is None:
            标题节点=(div({'class':'titleRow','data-dsh-css':样式模块}),)
        else:
            标题节点=tuple(页面节点工具.收集节点(自身.属性['renderSlot'](
                'conversation.session.header',{'hideChrome':规格.空白})))
        return header({
            'class':规格.类名,
            'data-dsh-css':样式模块,
            'data-window-drag':'',
        },
            div({
                'class':'headerLeading',
                'data-dsh-css':样式模块,
                'data-conversation-header-leading':'',
            },*页面节点工具.收集节点(自身.属性['renderSlot']('conversation.header.leading',{}))),
            div({'style':'display:contents'},*标题节点),
        )

