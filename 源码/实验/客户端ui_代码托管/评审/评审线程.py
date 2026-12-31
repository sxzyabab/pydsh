'留在代码旁边的一条评论。待提交的可以改或删'
from __future__ import annotations
lazy from pywebbridge.元素 import article,div,p,span
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_评审编写 import 所有样式,样式模块

__all__=['评审线程']


class 范围标签(span):
    '评论的行走范围或过时标记'
    def __init__(自身,文本:str):
        '颜色由 range 规则给'
        super().__init__({'data-dsh-css':样式模块,'class':'range'},文本)


class 评审线程(组件):
    '已发布和已加入输入框的记录留在原地。待提交的可以编辑'
    __样式表__=所有样式

    def 取线程(自身)->dict:
        '这一轮的评论线程'
        return 自身.属性.get('thread') or {}

    def 点击_删除按钮(自身,事件:object|None=None):
        '删掉这条待提交评论'
        线程=自身.取线程()
        回调=自身.属性.get('onEdit')
        if callable(回调):
            回调(线程.get('key'),None)

    def 渲染(自身)->object:
        '范围与正文常驻。过时标记和删除按钮按条件增减'
        属性=自身.属性
        线程=自身.取线程()
        选择=线程.get('selection') or {}
        评论=选择.get('comment') or {}
        if 评论.get('startLine')==评论.get('endLine'):
            范围文=str(评论.get('startLine') or '')
        else:
            范围文=str(评论.get('startLine') or '')+'-'+str(评论.get('endLine') or '')
        头子=[范围标签('评论 '+范围文)]
        if 属性.get('outdated'):
            头子.append(范围标签('代码已更新'))
        子=[
            div({'data-dsh-css':样式模块,'class':'threadHeader'},*头子),
            p({'data-dsh-css':样式模块,'class':'title'},评论.get('body') or ''),
        ]
        可删=线程.get('kind')=='pending' and not 属性.get('locked')
        if 可删:
            子.append(按钮('删除',变体='ghost',尺寸='sm',按下=自身.点击_删除按钮))
        return article({'data-dsh-css':样式模块,'class':'thread'},*子)
