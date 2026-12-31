'侧栏页签上的标题：等交互时一颗警告点，跑着时一枚转圈，其余用对话字形'
from __future__ import annotations
lazy from pywebbridge.元素 import span,text
lazy from ...客户端.ui_基础界面组件 import 组件,具名图标,状态点标记,状态点状态
lazy from .资源 import 解析侧边会话地址
lazy from .样式_侧边聊天 import 样式模块,所有样式

__all__=['侧边会话标题','标题状态']

会话列表变了='session/list-changed'#会话列表变了就重读标题
状态表变了='ui-session/status-changed'#运行与待处理变了就重读状态点

等待种类=('approval','plan-review','question')


def 标题状态(状态:object,运行中:object)->str:
    '待处理交互压过运行，运行压过空闲。未读完成不在侧栏上标记'
    待处理=None if 状态==None else 状态.get('pendingInteraction')
    种类=None if 待处理==None else 待处理.get('kind')
    if 种类 in 等待种类:
        return 'warning'
    if 运行中 is True:
        return 'ongoing'
    if 状态!=None and 状态.get('running') is True:
        return 'ongoing'
    return 'idle'


class 侧边会话标题(组件):
    '页签头上的状态标记与标题字。标题取会话行上的显示标题'
    __样式表__=所有样式
    必需份额=('页签','会话面','状态')
    __监听事件__=(会话列表变了,状态表变了)#列表或状态表变了就重画这一枚

    def 读子标识(自身)->str|None:
        '这张签指向的子会话'
        信息=自身.属性['页签'].读()
        return 解析侧边会话地址(信息['tab']['contentId'])

    def 读标题(自身,子标识:str|None)->str:
        '行上的显示标题；行还没到就用类型名'
        if 子标识==None:
            return '侧边对话'
        行=自身.属性['会话面'].list.取快照()['byId'].get(子标识)
        return '侧边对话' if 行==None else 行['displayTitle']

    def 读运行(自身,子标识:str|None)->bool:
        '列表行上的运行位'
        if 子标识==None:
            return False
        行=自身.属性['会话面'].list.取快照()['byId'].get(子标识)
        return 行!=None and 行.get('running') is True

    def 渲染(自身)->object:
        '字形或状态点在前，标题字在后'
        子标识=自身.读子标识()
        状态=None if 子标识==None else 自身.属性['状态'].读状态(子标识)
        标记=标题状态(状态,自身.读运行(子标识))
        if 标记=='idle':
            图标=具名图标.队列14({'size':16})
        else:
            图标=状态点标记(状态点状态(标记),'dot',12)
        return span({'class':'titleIcon','data-dsh-css':样式模块},
            图标,text(自身.读标题(子标识)))
