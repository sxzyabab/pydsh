'上下文压力用的 O(1) 表面 token 折叠。检查点只留合计和一个待用声明'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查

lazy from ....内核.会话 import 表面查询工具
lazy from ..异常 import 计量错误
lazy from ..计价.计价 import 计价工具
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=['表面折叠结果','表面投影工具']


@数据类(frozen=True)
class 表面折叠结果:
    '一条事件对运行中表面合计的影响。声明为 None 表示这一条之后不再携带'
    增量:int
    声明:dict|None


class 表面投影工具:
    '把一条已提交事件折到运行中的表面合计上'
    @staticmethod
    def 折叠(声明:dict|None,事件:会话事件)->表面折叠结果:
        '声明只对紧挨着的下一条替换有效。声明随投影检查点落盘，所以按原键保留 dict'
        种类=事件.类型
        if 种类=='compaction/summary' or 种类=='compaction/prune':
            范围=事件.数据['shadowedRange']
            return 表面折叠结果(0,{
                'start':范围['start'],
                'end':范围['end'],
                'tokens':事件.数据['shadowedTokenCount'],
            })
        if not 表面查询工具.是否表面事件(事件):
            return 表面折叠结果(0,None)
        消息=表面查询工具.事件派生消息(事件)
        令牌数=0 if 消息 is None else 计价工具.消息(消息)
        操作=事件.表面操作
        if 操作=='append':
            return 表面折叠结果(令牌数,None)
        #没有相邻计量事件时，有界状态重不出被替换区间的价格，折叠成零增量
        if 声明 is None:
            return 表面折叠结果(0,None)
        起点=操作['startSeq']
        终点=操作['endSeq']
        if 声明['start']!=起点 or 声明['end']!=终点:
            raise 计量错误(
                f'token 表面：序号 {事件.序号} 替换 {起点}-{终点} 没有相邻影子价格'
                f'（已武装的声明覆盖 {声明["start"]}-{声明["end"]}）'
            )
        return 表面折叠结果(令牌数-声明['tokens'],None)
