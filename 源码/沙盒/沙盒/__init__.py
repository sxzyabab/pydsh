'同机进程隔离服务：在宿主路径文件政策下包装精确子进程 argv'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from . import 异常,根,升级,诊断
lazy from .升级 import (
    更宽模式,
    升级目标,
    升级结果,
    升级工具,
    升级请求,
    升级审批,
)
lazy from .异常 import (
    沙箱不可用错误,
    沙箱不支持政策错误,
    沙箱升级错误,
    沙箱升级参数非法,
    沙箱升级不可用,
    沙箱升级被拒绝,
    沙箱升级已取消,
    沙箱非法根错误,
    失败码工具,
)
lazy from .根 import 沙盒根工具
lazy from .诊断 import 运行器失败工具,运行器失败明细,运行器失败规则,隔离结果
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..沙盒策略 import 沙箱政策

沙箱模式=('read-only','workspace-write','danger-full-access')
隔离沙箱模式=('read-only','workspace-write')
沙箱强制=('full','partial')

class 沙箱提供方(服务):
    '隔离必须返回强制 argv。禁止静默的未隔离透传'
    def __init__(自身,上下文:上下文):
        '登记为 sandbox'
        super().__init__(上下文,'sandbox')

    def 隔离(自身,参数表:list,政策:沙箱政策,信号:object=None)->隔离结果:
        '包装 argv，让它在本宿主上按政策隔离执行。参数表是精确 argv，政策按次携带'
        raise NotImplementedError('沙箱提供方必须由具体后端实现隔离')

__all__=[
    '沙箱提供方','沙箱不可用错误','沙箱升级错误','沙箱升级参数非法','沙箱升级不可用',
    '沙箱升级被拒绝','沙箱升级已取消','沙箱不支持政策错误','沙箱非法根错误','失败码工具',
    '沙箱模式','隔离沙箱模式','沙箱强制',
    '沙盒根工具',
    '更宽模式','升级目标','升级结果','升级工具',
    '升级请求','升级审批',
    '运行器失败工具',
    '运行器失败明细','运行器失败规则','隔离结果',
]
default=沙箱提供方
