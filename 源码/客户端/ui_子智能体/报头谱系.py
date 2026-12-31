'报头槽位：面包屑上的谱系切换，以及没有打开动作时的下级数量'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_子智能体报头谱系 import 所有样式
lazy from .名录下拉 import 名录下拉,会话变了,会话列表变了

__all__=['子智能体名录动作','子智能体报头谱系']


class 子智能体名录动作(组件):
    '根会话标题栏上的下级数量。子会话不画'
    __样式表__=所有样式
    必需份额=('会话面','uiSession',
        'openChild','openChildAside','refreshProjection')
    __监听事件__=(会话列表变了,)

    def 读本轮(自身)->bool:
        '这一场是不是子会话。子会话不画下拉'
        属性=自身.属性
        会话标识=属性['sessionId']
        表=属性['会话面'].list.取快照().get('byId')
        行=表.get(会话标识) if isinstance(表,dict) else None
        return not (isinstance(行,dict) and 行.get('origin')=='subagent')

    def 子组件(自身)->tuple:
        '根会话才有下拉'
        if 自身.读本轮() is not True:
            return ()
        属性=自身.属性
        return (('下拉',名录下拉,{
            'rootSessionId':属性['sessionId'],
            'variant':'count',
            '会话面':属性['会话面'],
            'uiSession':属性['uiSession'],
            'openChild':属性['openChild'],
            'openChildAside':属性['openChildAside'],
            'refreshProjection':属性['refreshProjection'],
        }),)

    def 渲染(自身)->object:
        '子会话交一个不占布局的空壳，根会话交出下拉坑'
        if 自身.读本轮() is not True:
            return span({'style':'display:contents'})
        return 自身.取坑('下拉')


class 子智能体报头谱系(组件):
    '面包屑上的标题切换，以及没有打开动作时的下级数量'
    __样式表__=所有样式
    必需份额=('会话','会话面','uiSession',
        'openChild','openChildAside','refreshProjection')
    __监听事件__=(会话变了,会话列表变了)

    def 读父标识(自身)->object|None:
        '谱系标识在谁名下。找不到父会话时是 None'
        #当前会话自己的地址对上时，父标识就在地址里
        属性=自身.属性
        谱系标识=属性['lineageSessionId']
        会话快照=属性['会话'].读快照()
        地址=None
        if 会话快照 is not None:
            子=会话快照.子智能体
            if isinstance(子,dict):
                地址=子.get('address')
        状态=属性['会话面'].list.取快照()
        父标识=None
        if isinstance(地址,dict) and 地址.get('childSessionId')==谱系标识:
            父标识=地址.get('parentSessionId')
        else:
            #否则到各会话的目录里找，再退到摘要上的父标识
            if isinstance(状态,dict):
                投影表=状态.get('projectionsBySession')
                if isinstance(投影表,dict):
                    for 候选,子快照 in 投影表.items():
                        值=子快照.get('values') if isinstance(子快照,dict) else None
                        表=值.get('subagentCatalog') if isinstance(值,dict) else None
                        if isinstance(表,list):
                            for 条目 in 表:
                                if isinstance(条目,dict) and 条目.get('id')==谱系标识:
                                    父标识=候选
                                    break
                        if 父标识 is not None:
                            break
                if 父标识 is None:
                    摘要表=状态.get('byId')
                    摘要=摘要表.get(谱系标识) if isinstance(摘要表,dict) else None
                    if isinstance(摘要,dict) and 摘要.get('origin')=='subagent':
                        父标识=摘要.get('parentId')
        return 父标识

    def 共用份额(自身)->dict:
        '两个下拉共用的动作与数据'
        属性=自身.属性
        return {
            '会话面':属性['会话面'],
            'uiSession':属性['uiSession'],
            'openChild':属性['openChild'],
            'openChildAside':属性['openChildAside'],
            'refreshProjection':属性['refreshProjection'],
        }

    def 子组件(自身)->tuple:
        '切换在前，计数在后。找不到父会话就都不建'
        父标识=自身.读父标识()
        if 父标识 is None:
            return ()
        属性=自身.属性
        共用=自身.共用份额()
        谱系标识=属性['lineageSessionId']
        切换份额=dict(共用)
        切换份额['rootSessionId']=父标识
        切换份额['currentSessionId']=谱系标识
        切换份额['variant']='switcher'
        切换份额['displayTitle']=属性['displayTitle']
        if 属性.get('openTitle') is not None:
            切换份额['openTitle']=属性['openTitle']
        声明=[('切换',名录下拉,切换份额)]
        if 属性.get('openTitle') is None:
            计数份额=dict(共用)
            计数份额['rootSessionId']=谱系标识
            计数份额['variant']='count'
            声明.append(('计数',名录下拉,计数份额))
        return tuple(声明)

    def 渲染(自身)->object:
        '切换在前，计数在后。找不到父会话时交一个不占布局的空壳'
        if 自身.读父标识() is None:
            return span({'style':'display:contents'})
        列=[]
        for 标识 in ('切换','计数'):
            坑=自身.取坑(标识)
            if 坑 is not None:
                列.append(坑)
        return span({'style':'display:contents'},*列)
