'代码托管页的居中态与节头'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,h2,span
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from .代码托管页公共 import 样式模块

__all__=[]


class 代码托管页主体:
    '等待、断开、节头和刷新'
    def 点击_刷新按钮(自身,事件:object|None=None):
        '重新检查。结束前图标转着'
        自身.正在刷新=True
        自身.刷新()
        回调=自身.属性.get('refresh')
        if callable(回调):
            回调()
        自身.正在刷新=False
        自身.刷新()

    def 点击_重连按钮(自身,事件:object|None=None):
        '断开后重试'
        回调=自身.属性.get('重连')
        if callable(回调):
            回调()

    def 居中描述(自身,断开:bool)->object:
        '没有状态时居中。断开才挂重试'
        文='无法加载变更请求面板' if 断开 else '变更请求'
        子=[span({'data-dsh-css':样式模块,'class':''},文)]
        if 断开:
            子.append(按钮('重试',变体='ghost',尺寸='sm',按下=自身.点击_重连按钮))
        return div({'data-dsh-css':样式模块,'class':'centered'},*子)

    def 节头描述(自身,条目表:list)->object:
        '标题带上条数，旁边是刷新按钮'
        钮子=[]
        坑=自身.取坑('标记')
        if 坑 is not None:
            钮子.append(坑)
        return div(
            {'data-dsh-css':样式模块,'class':'sectionHeader'},
            h2(
                {'data-dsh-css':样式模块,'class':'sectionTitle'},
                '本会话的变更请求 · '+str(len(条目表)),
            ),
            button({
                'data-dsh-css':样式模块,'class':'iconButton','type':'button',
                'aria-label':'刷新状态',
                '被点击时':自身.点击_刷新按钮,
            },*钮子),
        )
