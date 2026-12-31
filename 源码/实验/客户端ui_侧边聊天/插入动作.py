'助手消息上的插入按钮：把侧边对话里定稿的回复作为引用插回来源对话的撰写器'
from __future__ import annotations
lazy from pywebbridge.元素 import button
lazy from ...客户端.ui_基础界面组件 import 组件,描边图标集
lazy from .样式_侧边聊天 import 样式模块,所有样式

__all__=['侧边插入动作','定稿回复文本','对话变了']

对话变了='conversation/session-changed'#对话绑定广播
会话列表变了='session/list-changed'


def 定稿回复文本(快照:object,消息号:object)->str:
    '在这一份聊天快照里找消息号对上的回合收束，取正文块拼成一段'
    if not isinstance(快照,dict) or 消息号==None:
        return ''
    节点表=快照.get('nodes')
    if not isinstance(节点表,dict):
        return ''
    收束=None
    for 节点 in 节点表.values():
        if not isinstance(节点,dict) or 节点.get('kind')!='turn-tail':
            continue
        数据=节点.get('data')
        候选=None if not isinstance(数据,dict) else 数据.get('closing')
        if not isinstance(候选,dict):
            continue
        末=候选.get('finalNode')
        if isinstance(末,dict) and 末.get('messageId')==消息号:
            收束=候选
    if 收束==None:
        return ''
    段落=[]
    for 块 in 收束.get('blocks') or []:
        if isinstance(块,dict) and 块.get('kind')=='text':
            文=块.get('text')
            if isinstance(文,str):
                段落.append(文)
    return ''.join(段落).strip()


class 侧边插入动作(组件):
    '只在侧边对话的定稿回复上出现，且来源对话还没归档'
    __样式表__=所有样式
    必需份额=('会话标识','messageId','会话面','对话','控制器','工作区')
    __监听事件__=(对话变了,会话列表变了)

    def 来源标识(自身)->str|None:
        '这场是不是侧边对话由自己日志里的标记决定，来源取行上的父标识'
        子标识=自身.属性['会话标识']
        绑定=自身.属性['会话面'].binding(子标识)
        if 绑定==None:
            return None
        if 绑定.session.projections.面('sidechatSide').取快照()==None:
            return None
        行=自身.属性['会话面'].list.取快照()['byId'].get(子标识)
        return None if 行==None else 行.get('parentId')

    def 可用(自身,来源:str|None)->bool:
        '来源还在、且没归档才给按钮'
        if 来源==None:
            return False
        列表=自身.属性['会话面'].list.取快照()
        if 来源 not in 列表['byId']:
            return False
        return 来源 not in 自身.属性['工作区'].归档会话标识列

    def 读文本(自身)->str:
        '这一条消息的定稿正文。聊天目标按 chat 取当前快照'
        return 定稿回复文本(自身.属性['对话'].target('chat').取快照(),自身.属性['messageId'])

    def 渲染(自身)->object:
        '不满足条件时只交一个不占布局的空壳'
        空壳=button({'style':'display:none','type':'button','aria-hidden':'true'})
        if not 自身.可用(自身.来源标识()):
            return 空壳
        文本=自身.读文本()
        if 文本=='':
            return 空壳

        def 点(_事件:object=None):
            '把这段回复引用进来源对话'
            自身.属性['控制器'].插入主对话(自身.属性['会话标识'],文本)

        return button({
            'type':'button','class':'assistantAction','data-dsh-css':样式模块,
            'aria-label':'插入到主对话','title':'插入到主对话',
            'data-sidechat-insert':'','被点击时':点,
        },描边图标集.复制描边({'size':16}))
