'账号通知轮询配置。首页全局和插件配置用同一份校验'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 是否整值数
from ...工具.超时 import 定时器延迟上限毫秒
from .异常 import 账号通知错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['通知配置全局键','校验配置','发布首页']

通知配置全局键='__DSH_ACCOUNT_NOTIFICATIONS_CONFIG__'
默认轮询间隔=600000


def 校验配置(原始:dict|None=None)->dict:
    '缺席用 600000 毫秒。给出了就必须是 1 到 32 位有符号上限之间的整数'
    if 原始 is None:
        原始={}
    if type(原始) is not dict:
        raise 账号通知错误('账号通知配置必须是对象')
    if 'notificationPollIntervalMs' in 原始 and 原始['notificationPollIntervalMs'] is not None:
        值=原始['notificationPollIntervalMs']
    else:
        值=默认轮询间隔
    if not 是否整值数(值) or 值<1 or 值>定时器延迟上限毫秒:
        raise 账号通知错误(f'notificationPollIntervalMs 必须是 1 到 {定时器延迟上限毫秒} 的整数')
    return {'notificationPollIntervalMs':int(值)}


def 发布首页(上下文:上下文,已校验:dict):
    '网页壳渲染首页时写入轮询配置。同进程界面直接用校验结果，不读这个全局'
    def 写入(表:list):
        '追加一条全局注入'
        表.append({'kind':'global','name':通知配置全局键,'value':已校验})
    上下文.监听('webserver/index-inject',写入)
