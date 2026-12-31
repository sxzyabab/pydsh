'页签标题栏里的提交评审。只显示待提交数量、总结和三个决定'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,form,input,label,p,span,text,textarea
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_提交评审 import 所有样式,样式模块

__all__=['提交评审']

决定表=(('comment','评论'),('approve','批准'),('request-changes','请求更改'))


class 决定项(label):
    '一个评审决定：单选钮加文案'
    def __init__(自身,文案:str,选中:bool,变更:可调用):
        '决定值由外面的循环闭包记住'
        super().__init__({'data-dsh-css':样式模块},
            input({
                'type':'radio','name':'forge-review-event',
                'data-dsh-css':样式模块,
                'checked':选中,
                '已变更时':变更,
            }),
            span({},文案),
        )


class 提交评审(组件):
    '请求更改必须填总结。决定切换时用实时区域播报'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额。总结和决定从队列带进来'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        快照=自身.取快照()
        自身.正文=快照.get('body') or ''
        自身.决定=快照.get('event') or 'comment'

    def 取队列(自身)->object:
        '份额里的评审队列'
        return 自身.属性.get('queue')

    def 取快照(自身)->dict:
        '队列当前快照，没有队列就是空表'
        队列=自身.取队列()
        return 队列.快照() if 队列 is not None else {}

    def 取数量(自身)->int:
        '待提交的评论条数'
        return len(自身.取快照().get('comments') or ())

    def 拦住(自身,事件:object|None=None):
        '表单自己不导航'
        if 事件 is not None and hasattr(事件,'preventDefault'):
            事件.preventDefault()

    def 记下(自身):
        '总结与决定同步回队列'
        队列=自身.取队列()
        if 队列 is not None:
            队列.总结(自身.正文,自身.决定)

    def 输入(自身,事件:object|None=None):
        '记住总结'
        自身.正文=事件.target.value
        自身.记下()

    def 选决定(自身,值:str,事件:object|None=None):
        '换决定。队列里的值变了，下一轮由份额带出来'
        自身.决定=值
        自身.记下()
        自身.刷新()

    def 点击_提交按钮(自身,事件:object|None=None):
        '请求更改而没有总结时不发出'
        if 自身.决定=='request-changes' and 自身.正文.strip()=='' and 自身.取数量()==0:
            return
        回调=自身.属性.get('onSubmit')
        if callable(回调):
            回调(自身.正文,自身.决定)

    def 点击_关闭按钮(自身,事件:object|None=None):
        '关闭不提交'
        回调=自身.属性.get('onClose')
        if callable(回调):
            回调()

    def 渲染(自身)->object:
        '数量、总结、三个决定和两个按钮'
        总结子=[
            textarea({
                'class':'input','data-dsh-css':样式模块,
                'placeholder':'评审总结…',
                '输入中时':自身.输入,
            },text(自身.正文)),
        ]
        if 自身.决定=='request-changes':
            总结子.append(span({'class':'hint','data-dsh-css':样式模块},'请求更改时，请填写评审总结'))
        标签们=[]
        for 决定值,决定文案键 in 决定表:

            def 选(事件:object|None=None,钉决定:str=决定值):
                '换成这个决定'
                自身.选决定(钉决定)

            标签们.append(决定项(决定文案键,自身.决定==决定值,选))
        return form({'class':'form','data-dsh-css':样式模块,'被提交时':自身.拦住},
            p({'class':'count','data-dsh-css':样式模块},'待提交评论（'+str(自身.取数量())+'）'),
            label({'class':'summary','data-dsh-css':样式模块},*总结子),
            div({'class':'decisions','data-dsh-css':样式模块,'role':'radiogroup'},*标签们),
            按钮('提交评审',变体='primary',尺寸='sm',按下=自身.点击_提交按钮),
            按钮('关闭',变体='ghost',尺寸='sm',按下=自身.点击_关闭按钮),
        )
