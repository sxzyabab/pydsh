'从宿主清单和本页已加载集合推导看得见的三种状态'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..cordis服务端 import 插件包元,活动运行,最近运行,插件清单行

__all__=[
    '状态工具','清单变了','运行卡变了','主视图变了',
    '插件包元','活动运行','最近运行','插件清单行','清单快照','运行卡指针',
    '活动面','运行错误面','渲染失败面',
]
清单变了='ui-cordis/inventory-changed'#入口 清单源.发布 广播
运行卡变了='ui-cordis/run-cards-changed'#入口 运行卡仓.观察 广播
主视图变了='ui-session/main-view-changed'#uiSession.发布主视图 广播


@数据类(frozen=True)
class 清单快照:
    '面板与工具行共用的清单'
    行列表:tuple
    已移除:tuple
    已读:bool
    错误:str|None=None


@数据类(frozen=True)
class 运行卡指针:
    '一张成功运行卡在索引里的位置'
    键:str
    调用标识:object
    序号:object
    运行标识:object


@数据类(frozen=True)
class 活动面:
    '面板上一条活动运行'
    插件标识:object
    会话标识:object
    阶段:str
    请求标识:object=None
    包标识:object=None
    模式:object=None
    名称:object=None
    用途:object=None


@数据类(frozen=True)
class 运行错误面:
    '一行上的运行错误'
    插件标识:object
    消息:object
    原因:object


@数据类(frozen=True)
class 渲染失败面:
    '一行上的客户端渲染失败'
    插件标识:object
    槽:object
    消息:object
    已恢复:bool


class 状态工具:
    '从插件清单行找出包元，并推导看得见的状态'

    @staticmethod
    def 查找包元(行:插件清单行,包标识:object)->插件包元|None:
        '在插件行里找出这个不可变包。没有则是 None'
        for 包 in 行.包列表:
            if 包.包标识==包标识:
                return 包
        return None

    @staticmethod
    def 可见状态(行:插件清单行,包标识:object,已加载:object)->str:
        'idle、client-pending 或 running。已加载是本页现场行'
        运行=行.活动运行
        if 运行 is None or 运行.包标识!=包标识:
            return 'idle'
        包=状态工具.查找包元(行,包标识)
        if 包 is None or 包.有客户端半 is not True:
            return 'running'
        运行号=运行.运行标识
        for 现场 in 已加载:
            if 现场.插件标识==行.插件标识 and 现场.包标识==包标识 and 现场.运行标识==运行号:
                return 'running'
        return 'client-pending'
