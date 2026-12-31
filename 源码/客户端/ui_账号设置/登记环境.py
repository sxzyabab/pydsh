'账号界面的共享闭包与状态'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ..ui_主题 import 主题运行时
    from .平台页 import 平台页通道

__all__=['账号环境','账号操作','账号变了','主题变了','登录失效了','要登录了']

账号变了='account/changed'#账号快照变了，本模块 发布 广播
主题变了='theme/change'#主题服务广播
登录失效了='deepseek-account/session-expired'#账号控制器广播
要登录了='deepseek-account/model-sign-in-required'#账号控制器广播

class 账号环境:
    '登记期间共享的闭包与状态，建环境时逐项填入'


class 账号操作:
    '''账号域交给组件的服务对象。读是方法，写是方法，订阅走事实名。

    组件拿到的是这个对象，不再拿一袋读函数与订阅函数：宿主的快照只有这里
    一份，读方法返回它，变化由 发布 广播 账号变了。'''
    def __init__(自身,快照盒:dict,平台页通道:平台页通道,主题服务:主题运行时):
        '只记快照盒、平台页通道与主题服务，动作方法在建环境里逐个挂上'
        自身.快照盒=快照盒
        自身.平台页通道=平台页通道
        自身.主题服务=主题服务

    def 读账号(自身)->dict:
        '当前账号快照。两次变化之间是同一个对象'
        return 自身.快照盒['值']

    def 读平台页(自身)->dict|None:
        '当前平台页请求。没有请求时 None'
        return 自身.平台页通道.读页面()

    def 读主题(自身)->dict:
        '当前主题。主题服务自己持有，这里只转发'
        return 自身.主题服务.取主题()

    def 有运行任务(自身):
        '有没有还在用这个账号的任务。本树没有这个能力，恒抛'
        raise RuntimeError('本树没有 account.hasRunningAccountTasks')
