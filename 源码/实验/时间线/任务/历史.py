'任务图的一次原子修改、历史和加权进度。输入列表不会被改写'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from ..记录.校验任务 import 任务修订
lazy from .进度 import 任务进度工具
if 仅类型检查:
    from ..记录.校验任务 import 时间线任务
    from .进度 import 进度度量

__all__=['任务快照','任务历史工具']


@数据类(frozen=True)
class 任务快照:
    '拿来和上一次比较的任务语义字段，详情不进这份快照'
    父级: object
    标题: str
    说明: str
    状态: str
    进度: object
    完成: tuple
    权重: object
    笔记: str
    优先级: object

    def 到修订(自身,详情:str,时刻:object,先前进度:object)->任务修订:
        '按这次编辑生成一条历史修订'
        return 任务修订(
            自身.父级,自身.标题,自身.说明,自身.状态,自身.完成,
            自身.笔记,详情,自身.优先级,时刻,自身.进度,先前进度,自身.权重)


class 任务历史工具:
    '同一次耐久写入里记录任务图语义变化'
    @staticmethod
    def 记录任务历史(先前:list|tuple,任务表:list,时刻:object)->list:
        '同一次耐久写入里记下语义变化，包括组上推出来的进度'
        之前表={任务.标识:任务 for 任务 in 先前}
        旧度量=任务进度工具.度量全部(先前)
        新度量=任务进度工具.度量全部(任务表)
        结果=[]
        for 任务 in 任务表:
            旧=之前表.get(任务.标识)
            当前=任务历史工具.生成快照(任务,新度量.获取(任务.标识))
            先前快照=None if 旧 is None else 任务历史工具.生成快照(旧,旧度量.获取(旧.标识))
            历史=任务.历史 if 旧 is None else 旧.历史
            详情变了=任务.详情!=('' if 旧 is None else 旧.详情)
            if (not 详情变了) and 当前==先前快照:
                下一历史=历史
            else:
                条目=当前.到修订(
                    任务.详情[:400] if 详情变了 else '',
                    时刻,
                    None if 先前快照 is None else 先前快照.进度,
                )
                下一历史=历史+(条目,)
            结果.append(替换(任务,历史=下一历史))
        return 结果

    @staticmethod
    def 生成快照(任务:时间线任务,度量:进度度量|None)->任务快照:
        '按任务和度量生成比较快照'
        if 任务.状态=='retired':
            状态='retired'
        elif 度量 is None:
            状态=任务.状态
        else:
            状态=度量.状态
        if 度量 is None:
            进度=任务.完成[0]/任务.完成[1]
        else:
            进度=度量.进度
        return 任务快照(
            任务.父级,
            任务.标题,
            任务.说明,
            状态,
            进度,
            任务.完成,
            任务.时间份额,
            任务.笔记,
            任务.优先级,
        )
