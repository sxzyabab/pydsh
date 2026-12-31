'账号通知轮询配置。首页全局和插件配置用同一份校验'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.超时 import 定时器延迟上限毫秒
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['通知配置全局键','账号通知配置','账号通知配置工具']

通知配置全局键='__DSH_ACCOUNT_NOTIFICATIONS_CONFIG__'
默认轮询间隔=600000


class 账号通知配置(BaseModel):
    '未读通知的轮询间隔。缺席取默认，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    轮询间隔毫秒:int=Field(
        默认轮询间隔,alias='notificationPollIntervalMs',
        ge=1,le=定时器延迟上限毫秒,description='多久查一次未读通知')


class 账号通知配置工具:
    '账号通知轮询配置写入首页'

    @staticmethod
    def 发布首页(上下文:上下文,已校验:dict):
        '网页壳渲染首页时写入轮询配置。同进程界面直接用校验结果，不读这个全局'
        def 写入(表:list):
            '追加一条全局注入'
            表.append({'kind':'global','name':通知配置全局键,'value':已校验})
        上下文.监听('webserver/index-inject',写入)
