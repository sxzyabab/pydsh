'挂上操作卡片'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 挂载,注册表,卡片,提议行,样式_卡片,样式_提议行
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['操作卡片界面插件']


class 操作卡片界面插件:
    '挂上操作卡片。返回卸除函数'
    依赖=['slots','actionCards','agents']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记回合尾与提议行，槽位随本纤程卸下'
        挂载.操作卡片挂载(自身.上下文).登记界面()


default=操作卡片界面插件
