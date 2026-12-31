'propose_action 的一行过程：卡片标题，以及这张卡片有没有显示出来'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from enum import StrEnum
lazy from pywebbridge.元素 import button,pre,span,text
lazy from ..ui_基础界面组件 import 披露条,披露行样式表
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_提议行 import 样式模块,所有样式 as 提议行样式

__all__=['提议行状态','提议行材料','提议行','所有样式']

所有样式=(*提议行样式,*披露行样式表)

提议工具名='propose_action'#宿主登记的工具名，行按它键控
对话变了='conversation/session-changed'#调用块来自对话快照，快照换了这一行跟着换


class 提议行状态(StrEnum):
    '一行提议过程的状态。成员值就是上游写进 data-state 的那串'
    准备中='preparing'
    进行中='running'
    成功='ok'
    中断='stopped'
    失败='error'


状态文字=frozendict({
    提议行状态.准备中:'正在准备卡片',
    提议行状态.进行中:'正在提议',
    提议行状态.成功:'已提议',
    提议行状态.中断:'已中断',
    提议行状态.失败:'未显示',
})


@数据类(frozen=True)
class 提议行材料:
    '''一行提议过程要显示的三段文字。

    标题取参数里的 title；原因只在被拒绝的结果上展开，其余情况是空串。'''
    状态:提议行状态
    标题:str
    原因:str

    @classmethod
    def 从份额(类,属性:dict)->提议行材料:
        '把这一行的调用阶段与结果块收成三段文字。入口只在这里读一次份额'
        结果块=属性.get('block')
        if not isinstance(结果块,dict):
            结果块={}
        return 类(
            状态=类.读状态(属性,结果块),
            标题=类.读标题(结果块),
            原因=类.读原因(属性,结果块),
        )

    @staticmethod
    def 读状态(属性:dict,结果块:dict)->提议行状态:
        '准备中的调用还没有完整参数；被中断的算停过'
        if 属性.get('phase')=='preparing':
            return 提议行状态.准备中
        if 属性.get('phase')=='start':
            return 提议行状态.进行中
        错误=结果块.get('error')
        if isinstance(错误,dict) and 错误.get('code')=='interrupted':
            return 提议行状态.中断
        if 结果块.get('isError') is True:
            return 提议行状态.失败
        return 提议行状态.成功

    @staticmethod
    def 读原因(属性:dict,结果块:dict)->str:
        '只有被拒绝的结果才展开原因'
        if 属性.get('phase')!='result':
            return ''
        if 结果块.get('isError') is not True:
            return ''
        内容=结果块.get('content')
        if not isinstance(内容,list):
            return ''
        文本行=[]
        for 内容项 in 内容:
            if isinstance(内容项,dict) and 内容项.get('type')=='text':
                一行=内容项.get('text')
                if isinstance(一行,str):
                    文本行.append(一行)
        return '\n'.join(文本行)

    @staticmethod
    def 读标题(结果块:dict)->str:
        '参数里的标题。参数视图还在流式增长时也可能没有'
        参数=结果块.get('args')
        if 参数 is not None and callable(getattr(参数,'文本',None)):
            读到=参数.文本('title')
            return '' if 读到 is None else str(读到)
        if isinstance(参数,dict):
            标题=参数.get('title')
            return '' if 标题 is None else str(标题)
        return ''


class 提议行(组件):
    '按记录的参数和结果画一行。只有被拒绝的调用能展开'
    __样式表__=所有样式
    __监听事件__=(对话变了,)#状态、标题与拒绝原因都在调用块里，块换了整行跟着换

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记展开状态'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.展开=False

    def 渲染(自身)->object:
        '根带工具名与状态，里面是状态、标题、原因与检查按钮'
        材料=提议行材料.从份额(自身.属性)
        摘要=span(
            {'class':'summary','data-dsh-css':样式模块},
            span({},text(状态文字[材料.状态])),
            span({'class':'title','data-dsh-css':样式模块},text(材料.标题)),
        )
        子节点列表=[pre({'class':'reason','data-dsh-css':样式模块},text(材料.原因))]
        检查=自身.属性.get('inspect')
        if callable(检查):
            子节点列表.append(button({
                'type':'button',
                'class':'inspect',
                'data-dsh-css':样式模块,
                '被点击时':自身.绑检查(检查),
            },text('查看调用')))
        行=披露条(
            '操作卡片',
            打开=自身.展开 and 材料.原因!='',
            可展=材料.原因!='',
            折叠=摘要,
            子=子节点列表,
            切换=自身.点击_切换按钮,
            保持折叠=True,
        )
        #披露条不接额外属性，工具名与状态直接写进它的属性字典，随这一次建树落到根上
        行.属性['data-tool']=提议工具名
        行.属性['data-state']=材料.状态
        return 行

    def 绑检查(自身,检查:可调用)->可调用:
        '打开这张卡片'

        def 点击_检查按钮(事件:object=None):
            '回调只转发一次'
            检查(事件)
        return 点击_检查按钮

    def 点击_切换按钮(自身,事件:object=None):
        '展开或收起原因'
        自身.展开=not 自身.展开
        自身.刷新()
