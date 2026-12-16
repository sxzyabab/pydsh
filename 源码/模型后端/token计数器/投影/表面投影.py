'上下文压力用的 O(1) 表面 token 折叠。检查点只留合计和一个待用声明'
from dataclasses import dataclass

from ....内核.会话 import 事件派生消息, 是否表面事件
from ..异常 import 计量错误
from ..计价.计价 import 计价消息

__all__ = ['表面折叠结果', '折叠表面投影']


def 折叠表面投影(声明, 事件):
    '把一条已提交事件折到运行中的表面合计上。声明只对紧挨着的下一条替换有效'
    种类 = 事件['type']
    if 种类 == 'compaction/summary' or 种类 == 'compaction/prune':
        范围 = 事件['data']['shadowedRange']
        return 表面折叠结果(0, {
            'start': 范围['start'],
            'end': 范围['end'],
            'tokens': 事件['data']['shadowedTokenCount'],
        })
    if not 是否表面事件(事件):
        return 表面折叠结果(0, None)
    消息 = 事件派生消息(事件)
    令牌数 = 0 if 消息 is None else 计价消息(消息)
    操作 = 事件['surfaceOp']
    if 操作 == 'append':
        return 表面折叠结果(令牌数, None)
    # 没有相邻计量事件时，有界状态重不出被替换区间的价格，折叠成零增量
    if 声明 is None:
        return 表面折叠结果(0, None)
    起点 = 操作['startSeq']
    终点 = 操作['endSeq']
    if 声明['start'] != 起点 or 声明['end'] != 终点:
        raise 计量错误(
            f'token 表面：序号 {事件["seq"]} 替换 {起点}-{终点} 没有相邻影子价格'
            f'（已武装的声明覆盖 {声明["start"]}-{声明["end"]}）'
        )
    return 表面折叠结果(令牌数 - 声明['tokens'], None)


@dataclass
class 表面折叠结果:
    '一条事件对运行中表面合计的影响。声明为 None 表示这一条之后不再携带'
    增量: int
    声明: dict | None
