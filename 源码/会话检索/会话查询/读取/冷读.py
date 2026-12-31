'经持久化读句柄做的一次性冷会话读取'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ....内核.会话 import 轮次修复工具,会话事件

__all__=['逻辑源','冷读工具']


@数据类(frozen=True)
class 逻辑源:
    '一条逻辑会话的会话头、继承切口和事件。冷读、活快照和语料加载用同一份，不在中途拆成字典'
    会话头:object
    继承事件数:int
    事件:tuple
    事件状态:str|None=None


class 冷读工具:
    '打开读句柄、读完整已校验日志、关闭句柄，再补中断末回合闭合'

    @staticmethod
    def 读取(持久化:object,会话标识:str,信号:object=None)->逻辑源:
        '后端失败原样抛出'
        选项=None if 信号 is None else {'signal':信号}
        句柄=持久化.打开(会话标识,'read',选项)
        try:
            读取结果=句柄.读取事件切片(0,None,选项)
        except Exception:
            try:
                句柄.关闭()
            except Exception:
                pass#读已经失败，关闭再失败不替换原来的错误
            raise
        句柄.关闭()
        记录列表=读取结果['events']
        事件列表=[] if 记录列表 is None else [会话事件.从原始(记录) for 记录 in 记录列表]
        事件状态=读取结果['eventState'] if 'eventState' in 读取结果 else 'detached'
        return 逻辑源(
            句柄.header,
            getattr(句柄,'inheritedEventCount',0),
            tuple(事件列表+list(轮次修复工具.中断轮次关闭器(事件列表))),
            事件状态,
        )
