'''账号通知插件。上游页面半边是一条通知栈：经 remote.account 的
getNotifications 读未读通知、getNotificationContent 取当前语言正文、
reportNotificationEvent 上报 displayed、cta_clicked、dismissed 三种交互。
本树没有这三个通知接口，也没有账号通知流，所以这里不画通知栈、不建控制器、
不读正文、不上报；只保留轮询间隔的校验与首页全局注入。'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .配置 import 账号通知配置工具,账号通知配置
lazy from . import 异常,配置
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['账号通知界面插件']


class 账号通知界面插件:
    '校验轮询间隔并写入首页全局。没有通知接口，所以不发通知也不建控制器'
    依赖=[]
    Config=账号通知配置

    def __init__(自身,上下文:上下文,配置值:账号通知配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        账号通知配置工具.发布首页(上下文,配置值.model_dump(by_alias=True))

default=账号通知界面插件
