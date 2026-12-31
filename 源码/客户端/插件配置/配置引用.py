'一份已同步配置字段的只读引用：取值与订阅快照。没有写操作'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用

__all__=['已同步配置引用','已同步配置服务','同步配置工具']


class 已同步配置引用:
    '一个已同步的配置字段。get 读当前冻结值，订阅方拿变化通知'
    def __init__(自身,读取:可调用,订阅:可调用):
        '宿主那一半不重建这条链路'
        自身._读取=读取
        自身._订阅=订阅

    def get(自身)->object:
        '读当前冻结值。字段可能缺席，缺席就是 None'
        return 自身._读取()

    def subscribe(自身,监听:可调用)->可调用:
        '订阅变化，返回退订器'
        return 自身._订阅(监听)


class 已同步配置服务:
    '读别的包的已同步配置。插件自己那一份由 apply 直接收到'
    def __init__(自身,解析:可调用):
        自身._解析=解析

    def resolveConfigByPackage(自身,包名:str)->object:
        '取某个包当前激活那一份同步配置，没有激活时为 None'
        return 自身._解析(包名)


class 同步配置工具:
    '按包名取一份已同步配置'

    @staticmethod
    def 取同步配置(服务:已同步配置服务|None,包名:str)->object:
        '按包名取一份同步配置。没有该服务时抛错，不做静默回退'
        if 服务 is None:
            raise RuntimeError('客户端同步配置服务还没有安装')
        return 服务.resolveConfigByPackage(包名)
