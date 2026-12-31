'从会话列表快照里读主视图会话与该会话记录的预设'
from __future__ import annotations
__all__=['会话读取工具']


class 会话读取工具:
    '会话列表快照上的预设投影'

    @staticmethod
    def 会话预设(会话:dict|None)->str:
        '会话投影 projectionValues 里的 agentPreset。只有字符串才算，其余返回空串'
        if 会话 is None:
            return ''
        投影=会话.get('projectionValues')
        if not isinstance(投影,dict):
            return ''
        预设标识=投影.get('agentPreset')
        if isinstance(预设标识,str):
            return 预设标识
        return ''
