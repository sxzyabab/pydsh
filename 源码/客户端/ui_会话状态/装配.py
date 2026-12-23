'会话状态的界面入口。同进程里先确保宿主服务在，再装状态表'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .服务 import 会话状态服务
from . import 模型,确认,状态,阅读
from .状态 import 界面会话状态
from .阅读 import 安装阅读
from .异常 import 会话状态不可用错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['模型','确认','状态','阅读','会话状态入口插件']

def 安装(上下文:上下文)->界面会话状态:
    '状态表读宿主阅读记录、会话列表和账号之外的待处理快照'
    宿主阅读=上下文.get('sessionStatus')#同插件刚启动的子纤程提供，只能按名找
    if 宿主阅读 is None:
        raise 会话状态不可用错误(
            '会话状态服务没有起来：界面状态表要读宿主的阅读记录才能工作',
            {},RuntimeError('sessionStatus 未提供'))
    表=界面会话状态(上下文,上下文.sessions,上下文.uiSession.读全部待处理,宿主阅读)
    安装阅读(上下文,表,宿主阅读)
    return 表

class 会话状态入口插件:
    '启动阅读记录服务，再装界面状态表'
    依赖=['sessions','sessionPersistence','slots','uiSession']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        上下文.启动插件(会话状态服务)
        安装(上下文)

default=会话状态入口插件
