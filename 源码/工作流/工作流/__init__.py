'工作流能力缝的服务定义'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.cordis import 服务
from ...依赖.工具 import 获取内部数据
from . import 类型,运行时类型,异常
from .类型 import (
    工作流阶段,
    工作流元数据,
    工作流结果,
    工作流运行身份,
    工作流智能体信息,
    工作流智能体结束信息,
    工作流结果信息,
)
from .运行时类型 import 工作流启动请求
from .异常 import (
    工作流错误,工作流参数非法,工作流脚本解析错误,工作流元数据非法,工作流提供方缺失,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=[
    '工作流错误','工作流参数非法','工作流脚本解析错误','工作流元数据非法','工作流提供方缺失',
    '渲染监听错误',
    '工作流引擎',
    '工作流阶段','工作流元数据','工作流结果',
    '工作流运行身份','工作流智能体信息','工作流智能体结束信息','工作流结果信息',
    '工作流启动请求',
]

def 渲染监听错误(错误:object)->str:
    """在不破坏监听器收容的前提下渲染任意抛出值。
    返回 str(error)；连强制转换都抛错时返回固定标签
    """
    try:
        return str(错误)
    except Exception:
        return '[unrenderable thrown value]'

class 工作流引擎(服务):
    '无效请求先抛。销毁等到清理完，end 在写下结果时发一次'
    def __init__(自身,上下文:上下文):
        '向宿主注册名为 workflowEngine 的服务'
        服务.__init__(自身,上下文,'workflowEngine')

    def 启动(自身,请求:工作流启动请求)->object:
        '解析并执行脚本。返回存活运行，取结果阻塞到写下'
        raise NotImplementedError('WorkflowEngine.start')#子类必须实现

    def 发出工作流事件(自身,名称:str,*参数:object):
        """发出生命周期事件，同时收容并记录每个监听器的失败。
        名称是要派发的 workflow/* 事件；参数须匹配其声明签名。
        监听器按同步定死
        """
        派发参数=[名称,*参数]
        事件总线=获取内部数据(自身.ctx,'属性链')['事件']#事件总线，不经壳
        for 监听器 in 获取内部数据(事件总线,'解析监听器')(事件总线,'emit',派发参数):
            try:
                监听器(*参数)
            except Exception as 错误:
                自身.ctx.日志.警告('workflow: '+名称+' listener threw: '+渲染监听错误(错误))

default=工作流引擎#Cordis 默认导出
