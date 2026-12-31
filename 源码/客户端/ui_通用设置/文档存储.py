'设置文档存储：判断宿主有没有可打开的配置文件'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.原生命令 import 路径打开工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['文档状态','设置文档存储','文档变了']

文档变了='ui-settings/document-changed'#设置文档状态变化，组件按名字订阅


@数据类
class 文档状态:
    '打开配置文件这一格的状态。错误只在非 unavailable 时显示'
    状态:str='idle'
    打开中:bool=False
    错误:object=None


class 设置文档存储:
    '跟着设置描述判断有没有可打开的配置文件'
    def __init__(自身,上下文:上下文):
        '空闲。设置描述直接问设置控制器'
        自身.上下文=上下文
        自身.状态=文档状态()
        自身.跟随=None

    def 读快照(自身)->文档状态:
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 加载(自身):
        '跟随设置变化，并把当前有没有文档写进快照'
        if 自身.跟随 is None:
            自身.跟随=自身.上下文.configForms.订变化(自身.派生)
        自身.状态.状态='loading'
        自身.状态.错误=None
        自身.上下文.广播(文档变了)
        自身.派生()

    def 打开(自身):
        '就绪且没在打开时，请求宿主打开配置文件。并发点击并进同一次'
        状态=自身.状态
        if 状态.状态!='ready' or 状态.打开中:
            return
        状态.打开中=True
        状态.错误=None
        自身.上下文.广播(文档变了)
        try:
            路径=自身.上下文.settings.准备文档()
            路径打开工具.打开原生文本文件(路径,None)
        except Exception as 错误:
            状态.错误=str(错误)
        finally:
            状态.打开中=False
            自身.上下文.广播(文档变了)

    def 拆除(自身):
        '停止跟随设置变化'
        if 自身.跟随 is not None:
            自身.跟随()
            自身.跟随=None

    def 派生(自身):
        '看设置服务有没有可打开的文档。读不到时记不可用'
        try:
            设置=自身.上下文.获取服务('settings',False)
            有文档=设置 is not None and 设置.文档路径 is not None
        except Exception as 错误:
            自身.状态.状态='unavailable'
            自身.状态.错误=str(错误)
            自身.上下文.广播(文档变了)
            return
        if 有文档 is True:
            自身.状态.状态='ready'
        else:
            自身.状态.状态='unavailable'
        自身.状态.错误=None
        自身.上下文.广播(文档变了)
