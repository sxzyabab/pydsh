from __future__ import annotations
lazy from pywebbridge.元素 import span,text
lazy from ...ui_渲染器 import 页面节点工具
lazy from ...ui_基础界面组件 import 组件
lazy from ..组件共用 import 组件身份工具
lazy from .样式_用户文本 import 样式模块,所有样式
__all__=['用户文本','纯文本','会话引用','所有样式']

定义变了='conversation/definitions-changed'#用户文本规则注册表广播


class 用户文本(组件):
    '按规则把原文收成行内节点。失败时整段原文留下并上报'
    __样式表__=所有样式
    需要页面能力=True#回退节点与节点槽的锚要页面会话
    必需份额=('用户文本规则','renderSlot')
    __监听事件__=(定义变了,)#规则修订变了就换自己这一棵

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记求值器'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.求值器=None

    def 渲染(自身)->object:
        '节点槽按 id 挑选。没有登记就用回退文本'
        属性=自身.属性
        类名='ellipsis' if 属性.get('ellipsis') else 'root'
        规则源=属性['用户文本规则']
        规则源.读修订()
        #求值器只在第一次渲染时创建
        if 自身.求值器 is None:
            自身.求值器=规则源.createEvaluator()
        节点列=None
        错误=None
        try:
            if 自身.求值器 is not None:
                节点列=自身.求值器({'text':属性.get('text') or '','facts':属性.get('facts') or {}})
        except Exception as 原因:
            错误=原因
            节点列=None
        if 节点列 is None and 属性.get('reportTransformFailure') is not None:
            属性['reportTransformFailure'](错误)
        原文=属性.get('text') or ''
        if 节点列 is None:
            return span({'class':类名,'data-dsh-css':样式模块},text(原文))
        子=[]
        for 节点 in 节点列:
            段落=原文[节点['start']:节点['end']]
            属主={'node':节点,'raw':段落,'interactive':属性.get('interactive')}
            #文本节点优先用 display，缺了才退回原文切片
            if 节点['id']=='text':
                显示=节点['data'].get('display')
                回退=段落 if 显示 is None else 显示
            else:
                回退=段落
            回退节点=属性['页面能力'].会话.创建元素(span({},回退))
            画出=页面节点工具.收集节点(属性['renderSlot']('conversation.user.text.node',属主,{
                'entryKey':节点['id'],
                'fallback':回退节点,
            }))
            if len(画出)==0:
                子.append(回退节点)
            else:
                for 项 in 画出:
                    子.append(组件身份工具.落地(属性['页面能力'].会话,项))
        return span({'class':类名,'data-dsh-css':样式模块},*子)


class 纯文本(组件):
    '没有业务解释的原文。display 缺席时用原文'
    __样式表__=所有样式

    def 渲染(自身)->object:
        'display 为空串就什么都不显示'
        节点=自身.属性['node']
        显示=节点['data'].get('display')
        文=节点['data']['text'] if 显示 is None else 显示
        return span({'data-dsh-css':样式模块},text(文))


class 会话引用(组件):
    '已确认的会话标签。不自己发明导航'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '会话标签外观与原文 title'
        属性=自身.属性
        值={'data-appearance':'session','data-dsh-css':样式模块}
        if 属性.get('raw') is not None:
            值['title']=属性['raw']
        return span(值,text(属性['node']['data'].get('label') or ''))
