'页眉里显示或隐藏会话面板的开关'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,span,text
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 描边图标工具,常规描边
lazy from .元素标识 import 元素标识工具
lazy from .可见性 import 可见性工具
lazy from .槽位 import 槽名指示
lazy from .样式_会话面板开关 import 样式模块,所有样式

__all__=['会话面板开关','开关规格','开关规格工具','样式模块','所有样式']

会话面板变了='session-panel/changed'


@数据类(frozen=True)
class 开关规格:
    '''页眉开关这一轮要画的东西。
    够宽是这一会话有没有停靠空间，None 表示还没有聊天视图量过。
    可用为假时开关不响应，标签写明原因；打开为真才带 aria-controls。
    '''
    会话标识:object
    够宽:object
    展示中:bool
    可用:bool
    打开:bool
    标签:str
    名标识:str
    指示标识:str
    点击:object


class 开关规格工具:
    '页眉开关这一轮的规格读取'

    @staticmethod
    def 读开关规格(属性:dict)->开关规格:
        '''外部份额只在这里读一次，缺省语义如下。
        状态 交出各会话的停靠空间表与可见性；表里没有本会话时 够宽 是 None，开关按不可用画。
        呈现不是 hidden 才算展示中。
        toggle 缺席时按下不做事。
        '''
        if 'sessionId' not in 属性:
            raise ValueError('会话面板开关缺少 sessionId')
        会话标识=属性['sessionId']
        状态=属性['状态']
        够宽=状态.读会话室().get(会话标识)
        展示中=可见性工具.呈现于(
            够宽 is True,状态.读可见(),会话标识)!='hidden'
        可用=够宽 != None
        打开=可用 is True and 展示中 is True
        if 可用 is not True:
            标签='切换到「对话」视图后可显示会话面板'
        elif 打开 is True:
            标签='隐藏会话面板'
        else:
            标签='显示会话面板'
        标识=元素标识工具.开关元素标识(会话标识)
        点击=None
        if 'toggle' in 属性:
            点击=属性['toggle']
        return 开关规格(
            会话标识=会话标识,够宽=够宽,展示中=展示中,可用=可用,打开=打开,
            标签=标签,名标识=标识+'-name',指示标识=标识+'-indicators',
            点击=点击)


class 会话面板开关(组件):
    'conversation.session.header.utilities 的 session-panel 条目'
    __样式表__=所有样式
    需要页面能力=True
    必需份额=('状态',)
    __监听事件__=(会话面板变了,)#可见性与可停靠变了就换自己

    def 渲染(自身)->object:
        '按钮与指示点。指示点每轮重新问槽位要一次'
        规格=开关规格工具.读开关规格(自身.属性)
        指示=[]
        盒=None
        if 'renderSlot' in 自身.属性:
            盒=自身.属性['renderSlot'](槽名指示,{'panelShown':规格.打开})
        if 盒 != None:
            指示.append(盒)
        #无障碍名拼上指示点，打开时才指向面板根
        属性={
            'type':'button',
            'class':'按钮 ghost sm trigger',
            'data-dsh-css':样式模块,
            'id':元素标识工具.开关元素标识(规格.会话标识),
            'aria-expanded':'true' if 规格.打开 else 'false',
            'aria-labelledby':规格.名标识+' '+规格.指示标识,
            'title':规格.标签,
            'data-session-panel-toggle':'',
            '被点击时':自身.按下,
        }
        if 规格.打开 is True:
            属性['aria-controls']=元素标识工具.面板元素标识(规格.会话标识)
        if 规格.可用 is not True:
            属性['aria-disabled']='true'
        return button(属性,
            描边图标工具.描边图标({},'0 0 16 16',[
                'M6 3.5h7.5M6 8h7.5M6 12.5h7.5',
                'M2.6 3.5h.01M2.6 8h.01M2.6 12.5h.01',
            ],16,常规描边),
            span({
                'id':规格.名标识,
                'class':'name',
                'data-dsh-css':样式模块,
            },text('会话面板')),
            span({
                'id':规格.指示标识,
                'class':'indicators',
                'data-dsh-css':样式模块,
            },*指示))

    def 按下(自身,事件:object|None=None):
        '把这一会话交给切换。没有回调就什么都不做'
        规格=开关规格工具.读开关规格(自身.属性)
        回调=规格.点击
        if 回调 != None:
            回调(规格.会话标识)
        return None
