'侧边会话页签的正文与嵌入式对话内容'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span,text
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .资源 import 解析侧边会话地址
lazy from .样式_侧边聊天 import 样式模块,所有样式

__all__=['侧边会话页','侧边对话内容','固定聊天视图','对话变了']

对话变了='conversation/session-changed'#对话绑定广播


def 固定聊天视图(属性:dict)->object:
    '嵌进来的会话只渲染 chat 这一种视图'
    return 属性['renderSlot']('conversation.session',{'view':'chat'})


class 侧边对话内容(组件):
    '把共享对话内容当作嵌入式会话画出来。侧边会话总有继承历史，因此不画英雄'
    __样式表__=所有样式
    必需份额=('renderFactorySlot',)

    def 渲染(自身)->object:
        '内容工厂的嵌入式形态'
        对话=自身.属性['renderFactorySlot']('conversation.content',{
            'variant':'embedded','phase':'active','hero':False,
        },{'slots':{'views':固定聊天视图}})
        if 对话==None:
            return span({'style':'display:contents'})
        return div({'style':'display:contents'},对话)


class 侧边会话页(组件):
    '侧栏里的一场侧边会话。资源还没到时只写一行状态'
    __样式表__=所有样式
    必需份额=('页签','资源','renderSlot','SessionProvider')
    __监听事件__=(对话变了,)#子会话的聊天内容变了就换这一棵

    def 读资源(自身)->object:
        '这张签上钉着的资源快照'
        信息=自身.属性['页签'].读()
        return 自身.属性['资源'].取源(信息['tab']['contentId']).读快照()

    def 渲染(自身)->object:
        '资源有值就把对话内容交给会话提供者，否则写一行状态'
        快照=自身.读资源()
        值=None if not isinstance(快照,dict) else 快照.get('value')
        壳={'class':'root','data-dsh-css':样式模块,'data-sidebar-chat':'',
            'data-sidechat-tab':''}
        if 值==None:
            状态=None if not isinstance(快照,dict) else 快照.get('status')
            句=('这场侧边对话没能打开，它可能已经归档。'
                if 状态=='failed' else '正在读取这场侧边对话…')
            return div(壳,span({'class':'notice','data-dsh-css':样式模块,
                'role':'status'},text(句)))
        子=自身.属性['renderSlot']('sidechat.conversation',{})
        return div(壳,自身.属性['SessionProvider']({
            'session':值['reference'],'children':子,
        }))

    def 读子标识(自身)->str|None:
        '这张签指向的子会话。地址坏了就没有'
        信息=自身.属性['页签'].读()
        return 解析侧边会话地址(信息['tab']['contentId'])
