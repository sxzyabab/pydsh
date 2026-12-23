'write 与 edit 工具共享的沙箱升级 API：每调用策略解析、广告的升级字段、拒绝标记映射'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import replace as 替换
from ...沙盒.沙盒策略 import 政策解析请求
from ...沙盒.沙盒 import (#从 sandbox 导入升级 API（公开符号已是中文名）
    升级目标,
    批准升级,
    升级提示标记,
    沙箱拒绝标记,
    校验升级参数,
)
from .. import 文件系统 as fs
from .异常 import 工具文件系统错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...沙盒.沙盒策略 import 沙箱政策

class 文件系统沙箱控制器:
    '广告升级、解析每调用策略，并把拒绝映射成标记。'
    def __init__(自身,上下文:上下文):
        '有隔离却没有 sandboxPolicy 时加载失败。'
        自身.上下文=上下文
        默认模式=上下文.fs.沙箱模式
        自身.升级模式=[] if 默认模式 is None else list(升级目标)#无隔离则不广告升级
        自身.政策=None if 默认模式 is None else 上下文.获取服务('sandboxPolicy',False)
        if 默认模式 is not None and 自身.政策 is None:
            raise 工具文件系统错误('tool-fs：已挂载的文件系统有隔离，但缺少 ctx.sandboxPolicy')

    def 模式字段(自身)->dict:
        '隔离后端才调用。枚举是封闭升级目标，是否严格更宽留到执行时检查。'
        return {
            'sandbox_permissions':{
                'type':'string',
                'enum':list(自身.升级模式),
                'description':'对沙箱刚刚拒绝的那一次操作做一次性重试时，应使用的最窄更宽沙箱模式；重试前会请求用户批准。',
            },
            'justification':{
                'type':'string',
                'description':'与 sandbox_permissions 一起必填：用一句话向用户说明为什么这一次文件操作需要更宽的访问。请使用用户当前请求所用的语言。',
            },
        }

    def 解析政策(自身,工具名:str,参数:dict,执行:工具执行)->沙箱政策|None:
        '已批准的升级在执行前盖住常驻模式。会话 cwd 由策略解析带上，作为 workspace 根。'
        校验升级参数(参数['sandbox_permissions'] if 'sandbox_permissions' in 参数 else None,参数['justification'] if 'justification' in 参数 else None)
        智能体=执行.智能体
        请求=政策解析请求(智能体.session if 智能体 is not None else None)
        常驻政策=自身.政策.解析(请求) if 自身.政策 is not None else None
        if ('sandbox_permissions' not in 参数) or 参数['sandbox_permissions'] is None or ('justification' not in 参数) or 参数['justification'] is None:
            return 常驻政策
        if len(自身.升级模式)==0:
            raise 工具文件系统错误('sandbox_permissions 在此组合中不可用（没有可升级的隔离文件系统）')
        审批上下文={
            'approver':自身.上下文.获取服务('approval',False),
            'agent':智能体,
            'callId':执行.调用号,
            'toolName':工具名,
        }
        批准模式=批准升级(
            {'requestedMode':参数['sandbox_permissions'],'justification':参数['justification'],'effectiveMode':常驻政策.模式,'subject':'operation'},
            审批上下文,
        )
        return 替换(常驻政策,模式=批准模式)

    def 映射错误(自身,错误:Exception,政策:沙箱政策|None)->Exception:
        'FS_SANDBOX_DENIED 换成与 bash 相同的拒绝标记加升级提示，其它错误原样返回。'
        if not isinstance(错误,fs.沙箱拒绝):
            return 错误
        模式=政策.模式
        补救=fs.沙箱拒绝(沙箱拒绝标记(模式)+'\n'+升级提示标记('operation'))
        补救.__cause__=错误
        return 补救
