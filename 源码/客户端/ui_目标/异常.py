'目标界面的失败。会话不可用时抛这里，两处共用一句'
from __future__ import annotations

__all__=['目标错误']


class 目标错误(Exception):
    '目标界面抛出的失败'

    @staticmethod
    def 抛出会话不可用(会话标识:str):
        '绑定已经不在，不能读或改这一会话的目标'
        raise 目标错误(f'目标界面：会话 "{会话标识}" 不可用')
