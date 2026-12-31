'Agent 作用域派发器：把 Agent 主体接到它的作用域载体上'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..作用域 import 作用域载体
lazy from ...依赖.工具 import 获取内部数据#读事件总线内部成员
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=('派发器','派发工具')

class 派发器:
    '三路派发都注入主体。调用方给的 agent 盖不过真实主体'
    __slots__=('_上下文','_载体','_智能体','_事件总线','_解析监听器')

    def __init__(自身,上下文:上下文,智能体:object,载体:作用域载体|None=None):
        '记下上下文、主体与载体；载体缺席时当场铸一个'
        自身._上下文=上下文
        自身._智能体=智能体
        自身._载体=派发工具.智能体载体(智能体) if 载体 is None else 载体
        自身._事件总线=获取内部数据(上下文,'属性链')['事件']#构造期解析一次，热路径不再读内部数据
        自身._解析监听器=获取内部数据(自身._事件总线,'解析监听器')#监听器解析器

    @property
    def 载体(自身)->作用域载体:
        '作用域事件的路由载体'
        return 自身._载体

    def _融合(自身,载荷:dict)->dict:
        '注入主体，调用方载荷盖不过 agent'
        结果=dict(载荷)
        结果['agent']=自身._智能体
        return 结果

    def 发出(自身,名称:str,载荷:dict):
        '在 Agent 作用域内发即忘通知'
        参数=[自身._载体,名称,自身._融合(载荷)]
        for 回调 in 自身._解析监听器(自身._事件总线,'emit',参数):
            try:
                回调(*参数)
            except Exception as 错误:
                自身._上下文.日志.警告(
                    f'智能体事件 "{名称}" 监听器抛错: {错误}'
                )

    def 串行(自身,名称:str,载荷:dict)->object:
        '在 Agent 作用域内按序等待派发'
        return 自身._上下文.广播(自身._载体,名称,自身._融合(载荷))

    def 瀑布(自身,名称:str,载荷:dict,*剩余:object)->object:
        '在 Agent 作用域内做环绕中间件派发'
        return 自身._上下文.链式拦截(
            自身._载体,名称,自身._融合(载荷),*剩余
        )

@数据类(frozen=True)
class 组装上下文:
    '提示词组装要的智能体与作用域。系统提示词仍按 agent、scope 读字典'
    智能体:object
    作用域:object

    def 转字典(自身)->dict:
        '交给系统提示词前按原键组回'
        return {'agent':自身.智能体,'scope':自身.作用域}

class 派发工具:
    '围绕提示词组装上下文构造的操作'

    @staticmethod
    def 为组装构建上下文(智能体:object)->dict:
        '构建把 Agent 与作用域一起设好的提示词组装上下文'
        return 组装上下文(智能体,智能体).转字典()

    @staticmethod
    def 智能体载体(智能体:object)->作用域载体:
        '为一个 Agent 主体构建融合作用域载体'
        return 作用域载体.为目标构建(智能体,智能体)#以 Agent 自身为键

    @staticmethod
    def 发出智能体事件(上下文:上下文,智能体:object,名称:str,载荷:dict):
        '发出一条受控 Agent 通知，不分配常驻派发器'
        派发器(上下文,智能体).发出(名称,载荷)
