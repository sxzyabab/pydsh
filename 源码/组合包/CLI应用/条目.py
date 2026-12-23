'命令行应用的插件行：基础行去掉交互凭据，运行器由启动追加'
from __future__ import annotations

__all__=['命令行基础条目']


def 命令行基础条目(主目录:str,工作根:str)->list:
    '基础插件行，去掉一次性调用不用的凭据与账号交互'
    from ..嵌入式 import 基础条目
    排除={'credentials','deepseek-account'}#一次性调用用启动时凭据
    return [项 for 项 in 基础条目(主目录,工作根) if 项[0] not in 排除]
