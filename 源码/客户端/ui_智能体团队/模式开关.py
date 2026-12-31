'撰写器尾部右侧的团队开关：点一下保存选择，关闭前按需先确认'
from __future__ import annotations
lazy from pywebbridge.元素 import button,span,text
lazy from ..ui_基础界面组件 import 组件
lazy from .异常 import 智能体团队界面错误
lazy from .槽位 import 会话变了,模型选择投影键,投影键,投影变了
lazy from .样式_模式开关 import 样式模块,所有样式

__all__=['模式开关徽标']


class 模式开关徽标(组件):
    'conversation.input.right 的 agent-team 条目。记下过模型请求的会话要先确认'
    __样式表__=所有样式
    必需份额=('会话面','会话标识','切换器','关闭请求')
    __监听事件__=(投影变了,会话变了)#模式与最近模型选择都在投影上

    def __init__(自身,属性:dict):
        '保存中与失败句留在实例上，选择本身不在这里'
        super().__init__(属性)
        自身.保存中=False
        自身.失败文=None

    def 读绑定(自身)->object:
        '这一场会话的界面绑定。不在线时是 None'
        return 自身.属性['会话面'].binding(自身.属性['会话标识'])

    def 读模式(自身,绑定:object)->bool|None:
        '当前保存的开关。投影缺席当成没开启'
        投影=绑定.session.projections.面(投影键).取快照()
        if not isinstance(投影,dict):
            return None
        return 投影.get('enabled') is True

    def 是子会话(自身)->bool:
        '子智能体会话不画团队开关。已在册的子会话与已指定地址的孩子都算'
        标识=自身.属性['会话标识']
        if 自身.属性['会话面'].subagentAddress(标识) is not None:
            return True
        表=自身.属性['会话面'].list.取快照().get('byId')
        行=表.get(标识) if isinstance(表,dict) else None
        return isinstance(行,dict) and 行.get('origin')=='subagent'

    def 渲染(自身)->object:
        '子会话不画；没有绑定或没有投影时也不占位置；其余画一枚可点的徽标'
        if 自身.是子会话() is True:
            return span({'style':'display:contents'})
        绑定=自身.读绑定()
        if 绑定 is None:
            return span({'style':'display:contents'})
        启用=自身.读模式(绑定)
        if 启用 is None:
            return span({'style':'display:contents'})
        属性={
            'type':'button','class':'chip','data-dsh-css':样式模块,
            'aria-label':'智能体团队协作',
            'aria-pressed':'true' if 启用 else 'false',
            '被点击时':自身.点击_开关,
        }
        if 自身.保存中 is True:
            属性['disabled']=True
        子=[
            span({'class':'label','data-dsh-css':样式模块},
                text('智能体团队协作')),
            span({'class':'state','data-dsh-css':样式模块},
                text('开启' if 启用 else '关闭')),
        ]
        块=[button(属性,*子)]
        if 自身.失败文 is not None:
            块.append(span({'class':'error','data-dsh-css':样式模块,
                'role':'status'},text(自身.失败文)))
        return span({'class':'wrap','data-dsh-css':样式模块},*块)

    def 点击_开关(自身,_事件:object=None):
        '开启直接保存；关闭在会话记过模型请求后先请确认'
        if 自身.保存中 is True or 自身.是子会话() is True:
            return
        标识=自身.属性['会话标识']
        绑定=自身.读绑定()
        if 绑定 is None:
            return
        启用=自身.读模式(绑定)
        if 启用 is None:
            return
        if 启用 is False:
            自身.提交(标识,True)
            return
        选择=绑定.session.projections.面(模型选择投影键).取快照()
        记过请求=isinstance(选择,dict) and 选择.get('lastUsed') is not None
        if 记过请求 is True:
            自身.属性['关闭请求'].设置({'sessionId':标识})
            return
        自身.提交(标识,False)

    def 提交(自身,标识:object,启用:bool):
        '先记保存中再写选择。失败句留在徽标旁边等重试'
        自身.保存中=True
        自身.失败文=None
        自身.刷新()
        失败=None
        try:
            自身.属性['切换器'].切换(标识,启用)
        except 智能体团队界面错误 as 错误:
            失败=str(错误)
        自身.保存中=False
        自身.失败文=失败
        自身.刷新()
