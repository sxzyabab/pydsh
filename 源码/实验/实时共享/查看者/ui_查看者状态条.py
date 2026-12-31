'页面自己说明为什么还没显示共享会话，以及读者能做的事'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..分享选项 import 分享选项工具
lazy from .样式_查看者状态条 import 样式模块,所有样式
__all__=['查看者状态条']

状态标识='liveshare-viewer-status'
状态步骤={
    'invalid':{
        'message':'viewer.status.invalid',
        'hint':'viewer.status.invalidHint',
        'actions':[{'kind':'directory','label':'viewer.action.directory'}],
    },
    'offline':{
        'message':'viewer.status.offline',
        'hint':'viewer.status.offlineHint',
        'actions':[{'kind':'retry','label':'viewer.action.retry'}],
    },
    'stopped':{
        'message':'viewer.status.stopped',
        'hint':'viewer.status.stoppedHint',
        'actions':[{'kind':'directory','label':'viewer.action.directory'}],
    },
    'expired':{
        'message':'viewer.status.expired',
        'hint':'viewer.status.expiredHint',
        'actions':[{'kind':'directory','label':'viewer.action.directory'}],
    },
    'reauthenticate':{
        'message':'viewer.status.reauthenticate',
        'actions':[{'kind':'sign-in','label':'viewer.action.signIn'}],
    },
    'unavailable':{
        'message':'viewer.status.unavailable',
        'hint':'viewer.status.unavailableHint',
        'actions':[{'kind':'reload','label':'viewer.action.reload'}],
    },
    'connecting':{
        'message':'viewer.status.connecting',
        'actions':[],
    },
}


def 根样式(显示:str)->dict:
    '状态条整页压在视口上沿，没有可说的步骤时收起'
    return {
        'position':'fixed','left':'50%','top':'12px',
        'transform':'translateX(-50%)',
        'z-index':'2147483000',
        'max-width':'min(640px, calc(100vw - 32px))',
        'padding':'12px 16px','border-radius':'10px',
        'font':'13px/1.5 system-ui, sans-serif','text-align':'center',
        'display':显示,
    }


class 查看者状态条(组件):
    '一页只有一条。ready 时藏起来'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '说明、提示和每个动作一颗按钮。没有可说的步骤时整条收起'
        #这一步没有文案就藏起
        状态=自身.属性.get('状态')
        预=状态步骤.get(状态)
        显示='none' if 预 is None else 'block'
        子节点=[]

        #按步骤表拼说明、提示和动作
        if 预 is not None:
            译函数=自身.属性.get('t')
            子节点.append(div({
                'id':'liveshare-viewer-status-message',
            },分享选项工具.获取文案(译函数,预['message'])))
            if 'hint' in 预:
                子节点.append(div({
                    'id':'liveshare-viewer-status-hint',
                },分享选项工具.获取文案(译函数,预['hint']),样式={
                    'opacity':'0.8',
                    'font-size':'12px',
                    'margin-top':'2px',
                }))
            for 一项 in 预['actions']:
                子节点.append(button({
                    'type':'button',
                    'data-liveshare-action':一项['kind'],
                    '被点击时':自身.点击_动作按钮(一项['kind']),
                },分享选项工具.获取文案(译函数,一项['label']),样式={
                    'margin-top':'8px',
                    'cursor':'pointer',
                }))

        #挂上状态条标记
        return div({
            'id':状态标识,'class':'banner','data-dsh-css':样式模块,
            'role':'status','aria-live':'polite',
        },*子节点,样式=根样式(显示))

    def 点击_动作按钮(自身,种类:str)->可调用:
        '读者点的动作交给当前份额'
        def 点击_动作项(事件:object=None):
            '事件被忽略'
            动作=自身.属性.get('onAction')
            if callable(动作):
                动作(种类)
        return 点击_动作项
