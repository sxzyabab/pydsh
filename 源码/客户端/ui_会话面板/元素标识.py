'把同一会话的开关和面板用 DOM id 串起来'
from __future__ import annotations

__all__=['元素标识工具']


class 元素标识工具:
    '同一会话的面板根与页眉开关的 DOM id'

    @staticmethod
    def 面板元素标识(会话标识:object)->str:
        '面板根元素 id，开关的 aria-controls 指向它'
        return 'dsh-session-panel-'+str(会话标识)

    @staticmethod
    def 开关元素标识(会话标识:object)->str:
        '页眉开关 id，覆盖层从键盘关掉时焦点回到这里'
        return 'dsh-session-panel-toggle-'+str(会话标识)
