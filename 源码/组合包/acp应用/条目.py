'ACP 应用的插件行：基础行去掉模型标题生成，桥由启动挂载'
from __future__ import annotations

__all__=['ACP基础条目']


def ACP基础条目(主目录:str,工作根:str)->list:
    '基础插件行，去掉 ACP 不暴露标题面所需的模型标题生成'
    from ..嵌入式 import 基础条目
    排除={'session-title-llm'}#ACP 没有标题面，确定性回退标题仍持久
    return [项 for 项 in 基础条目(主目录,工作根) if 项[0] not in 排除]
