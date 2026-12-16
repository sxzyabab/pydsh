'''工具调度的执行上下文、结局，以及待派发和已落定两种状态。

执行对象自己装着推迟的上下文，不再另挂伴生表。
'''
from dataclasses import dataclass,field
from enum import Enum

__all__=[
    '并发模式','工具执行','工具结果','待派发','已落定',
]

class 并发模式(Enum):
    '一次调用能否与其他调用同时运行。没有分类器或分类器求值失败一律独占'
    并行='parallel'
    独占='exclusive'

@dataclass(eq=False)
class 工具执行:
    '一次工具调用的执行上下文。同一实例被工具、守卫与后处理共享，eq=False 保留对象同一性'
    令牌:object
    调用号:str
    根调用号:str
    工具名:str
    智能体:object=None
    父令牌:object=None
    模式:object=None#调用解析到的模型可见模式快照
    定义:object=None#调用解析到的工具定义，派发与归一都认同一份
    参数:object=None
    推迟的上下文:list=field(default_factory=list)
    要结束本轮:bool=False
    内容投影:object=None
    内容最终化:object=None

    def 推迟上下文(自身,上下文块):
        '把一块上下文推迟到外层结果'
        自身.推迟的上下文.append(上下文块)

    def 终止本轮(自身):
        '要求外层在本次调用后结束本轮'
        自身.要结束本轮=True

    def 取走内容投影(自身):
        '取走执行前内容投影；重复调用拿到 None'
        投影=自身.内容投影
        自身.内容投影=None
        return 投影

    def 取走内容最终化(自身):
        '取走工具自有内容变换；重复调用拿到 None'
        最终化=自身.内容最终化
        自身.内容最终化=None
        return 最终化

@dataclass(eq=False)
class 工具结果:
    '一次工具派发的结局，写会话时才物化成字典。eq=False 按同一实例认出本派发'
    内容:list
    是否错误:bool
    错误:dict=None
    元数据:object=None
    附加上下文:list=field(default_factory=list)
    结束本轮:bool=False
    函数体值:object=None

    @staticmethod
    def 自字典(候选):
        '把环绕包装器写出的字典收成结果对象。字段名沿用会话事件的线格式'
        return 工具结果(
            内容=list(候选['content']),
            是否错误=候选.get('isError') is True,
            错误=候选.get('error'),
            元数据=候选.get('meta'),
            附加上下文=list(候选['additionalContexts']) if 'additionalContexts' in 候选 else [],
            结束本轮=候选.get('concludesTurn') is True,
            函数体值=候选.get('value'),
        )

    def 换成(自身,内容=None,附加上下文=None,元数据=None):
        '按需替换若干字段，其余原样'
        return 工具结果(
            内容=list(自身.内容) if 内容 is None else list(内容),
            是否错误=自身.是否错误,
            错误=自身.错误,
            元数据=自身.元数据 if 元数据 is None else 元数据,
            附加上下文=list(自身.附加上下文) if 附加上下文 is None else list(附加上下文),
            结束本轮=自身.结束本轮,
            函数体值=自身.函数体值,
        )

@dataclass(frozen=True)
class 待派发:
    '策略与守卫都放行，等派发函数体'
    执行:工具执行

    def __rshift__(自身,下一站):
        '把待派发的执行推进下一站。下一站须实现 接收()'
        return 下一站.接收(自身)

@dataclass(frozen=True)
class 已落定:
    '已经有结果。须后执行 决定还要不要跑有序后执行'
    执行:工具执行
    结果:工具结果
    须后执行:bool=False

    def __rshift__(自身,下一站):
        '把已落定的执行推进下一站。下一站按 须后执行 自行决定还要不要跑后执行'
        return 下一站.接收(自身)
