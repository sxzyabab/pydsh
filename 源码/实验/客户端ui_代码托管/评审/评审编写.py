'点加号之后的纯文本评论框。只有点按钮才提交'
from __future__ import annotations
lazy from pywebbridge.元素 import div,form,text,textarea
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_评审编写 import 所有样式,样式模块

__all__=['评审编写']


class 评审编写(组件):
    '换行和输入法留在框里。加到输入框或发布才把正文交出去'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额与草稿正文'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.正文=''

    def 拦住(自身,事件:object|None=None):
        '表单自己不导航'
        if 事件 is not None and hasattr(事件,'preventDefault'):
            事件.preventDefault()

    def 输入(自身,事件:object|None=None):
        '只记住文字，不提交'
        自身.正文=事件.target.value

    def 点击_取消按钮(自身,事件:object|None=None):
        '关掉，不提交'
        回调=自身.属性.get('onCancel')
        if callable(回调):
            回调()

    def 点击_加入按钮(自身,事件:object|None=None):
        '放进主输入框'
        回调=自身.属性.get('onAdd')
        if callable(回调):
            回调(自身.正文)

    def 点击_发布按钮(自身,事件:object|None=None):
        '立刻发布这一条'
        回调=自身.属性.get('onPublish')
        if callable(回调):
            回调(自身.正文)

    def 渲染(自身)->object:
        '一行提示框，加三个动作'
        动作=[
            按钮('取消',变体='ghost',尺寸='sm',按下=自身.点击_取消按钮),
            按钮('添加到输入框',变体='ghost',尺寸='sm',按下=自身.点击_加入按钮),
        ]
        if 自身.属性.get('canPublish'):
            动作.append(按钮('发布单条评论',变体='primary',尺寸='sm',按下=自身.点击_发布按钮))
        return form({
            'data-dsh-css':样式模块,'class':'root',
            '被提交时':自身.拦住,
        },
            textarea({
                'class':'input','data-dsh-css':样式模块,
                'placeholder':'留下评论…',
                '输入中时':自身.输入,
            },text(自身.正文)),
            div({'data-dsh-css':样式模块,'class':'actions'},*动作),
        )
