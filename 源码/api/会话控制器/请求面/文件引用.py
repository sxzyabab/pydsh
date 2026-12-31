'会话控制器文件引用适配器'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....依赖.cordis import 服务
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['会话文件引用']

class 会话文件引用(服务):
    '在已解析智能体上列出文件引用候选'
    依赖=['fileReferences']

    def __init__(自身,上下文:上下文):
        '登记 sessionFileReferences 服务'
        super().__init__(上下文,'sessionFileReferences')

    def 列出文件引用(自身,智能体:object,查询:object,信号:object)->object:
        '委托给已组合的 fileReferences 提供方'
        return 自身.ctx.fileReferences.列举候选(智能体,查询,None)
