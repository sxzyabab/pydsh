'系统提示在某个事件上的解释。字段用上游英文键'
from __future__ import annotations

__all__=['系统提示工具']


class 系统提示工具:
    '系统提示状态的纯折叠'

    @staticmethod
    def 检视(先前:dict|None,事件:object)->dict|None:
        '系统消息或表面替换之后的提示状态。没有新事实时沿用先前'
        if not isinstance(事件,dict):
            return 先前
        数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
        if 事件.get('type')=='system/message':
            return {
                'text':数据.get('text') if 数据.get('text') is not None else (None if 先前 is None else 先前.get('text')),
                'seq':事件.get('seq'),
            }
        if 先前 is None:
            return None
        return 先前

