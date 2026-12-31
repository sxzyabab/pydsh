'可见且聚焦的主视图，在一拍之后确认已经出现在正文里的回合'
from __future__ import annotations

__all__=['确认工具','帧等待毫秒']

帧等待毫秒=16#一次显示的间隔。原先用 requestAnimationFrame，改成进程内定时堆


class 确认工具:
    '确认钩子用的打开状态读取'

    @staticmethod
    def 打开状态(会话:object)->str|None:
        '这份界面会话没有取快照时不当成打开，确认不会发出'
        读=getattr(会话,'取快照',None)
        if 读 is None:
            return None
        return 读().打开状态
