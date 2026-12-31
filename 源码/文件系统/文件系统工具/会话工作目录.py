'文件系统调用的当前目录。非智能体调用不设目录，交给提供方默认'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..文件系统 import 解析选项
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

class 会话目录工具:
    '把工具执行上下文解析成文件系统后端认的调用选项'

    @staticmethod
    def 会话解析选项(上下文:上下文,执行:工具执行)->解析选项:
        '有智能体时把它的工作目录带进选项；目录消失时回到原项目'
        智能体=执行.智能体
        if 智能体 is None:
            return 解析选项()
        return 解析选项(上下文.workingDirectory.确保目录(智能体))
