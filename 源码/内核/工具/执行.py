'''工具调度的执行上下文、结局、两种派发前状态，以及派发前后两类决策。

执行对象自己装着推迟的上下文，不再另挂伴生表。策略决定只在
tools/pre-execute 与 tools/post-execute 两条瀑布上以字典出现，收进来就成对象。
'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,field as 字段默认
lazy from enum import Enum
lazy from ...工具.值 import json值工具,解析数据类,字段,任意json,字段要求工具
lazy from ...基础设施.通用工具 import 重载运算符
lazy from .异常 import 工具错误

__all__=[
    '并发模式','工具执行','工具结果','待派发','已落定',
    '预执行决策','预执行允许','预执行拒绝','预执行取消','预执行询问',
    '后执行决策','后执行接受','后执行拦截',
]

class 并发模式(Enum):
    '一次调用能否与其他调用同时运行。没有分类器或分类器求值失败一律独占'
    并行='parallel'
    独占='exclusive'

@数据类(eq=False)
class 工具执行:
    '一次工具调用的执行上下文。同一实例被工具、守卫与后处理共享，eq=False 保留对象同一性'
    令牌:object
    调用号:str
    根调用号:str
    工具名:str
    智能体:object=None
    父令牌:object=None
    定义:object=None#调用解析到的工具定义，派发与归一都认同一份
    参数:object=None
    推迟的上下文:list=字段默认(default_factory=list)
    要结束本轮:bool=False
    内容投影:object=None
    内容最终化:object=None

    def 推迟上下文(自身,上下文块:object):
        '把一块上下文推迟到外层结果'
        自身.推迟的上下文.append(上下文块)

    def 终止本轮(自身):
        '要求外层在本次调用后结束本轮'
        自身.要结束本轮=True

    def 取走内容投影(自身)->object|None:
        '取走执行前内容投影；重复调用拿到 None'
        投影=自身.内容投影
        自身.内容投影=None
        return 投影

    def 取走内容最终化(自身)->object|None:
        '取走工具自有内容变换；重复调用拿到 None'
        最终化=自身.内容最终化
        自身.内容最终化=None
        return 最终化

@数据类(eq=False)
class 工具结果:
    '一次工具派发的结局，写会话时才物化转字典。eq=False 按同一实例认出本派发'
    内容:list
    是否错误:bool
    错误:dict=None
    元数据:object=None
    附加上下文:list=字段默认(default_factory=list)
    结束本轮:bool=False
    函数体值:object=None

    @staticmethod
    def 从原始(候选:dict)->工具结果:
        '把环绕包装器写出的字典收成结果对象。字段名沿用会话事件的线格式'
        return 工具结果(
            内容=list(候选['content']),
            是否错误='isError' in 候选 and 候选['isError'] is True,
            错误=候选['error'] if 'error' in 候选 else None,
            元数据=候选['meta'] if 'meta' in 候选 else None,
            附加上下文=list(候选['additionalContexts']) if 'additionalContexts' in 候选 else [],
            结束本轮='concludesTurn' in 候选 and 候选['concludesTurn'] is True,
            函数体值=候选['value'] if 'value' in 候选 else None,
        )

    def 转字典(自身)->dict:
        '''写出耐久呈现字典，每次都是新的一份。

        函数体值已由 结果归整工具.快照工具值 快照过，这里直接并入，不再走一次 JSON 往返
        '''
        呈现={'content':自身.内容,'isError':自身.是否错误}
        if 自身.错误 is not None:
            呈现['error']=自身.错误
        if 自身.元数据 is not None:
            呈现['meta']=自身.元数据
        if len(自身.附加上下文)>0:
            呈现['additionalContexts']=自身.附加上下文
        if 自身.是否错误:
            return json值工具.快照json值(呈现)
        if 自身.结束本轮:
            呈现['concludesTurn']=True
        脱离=json值工具.快照json值(呈现)
        脱离['value']=自身.函数体值
        return 脱离

    def 换成(自身,内容:list|None=None,附加上下文:list|None=None,元数据:object=None)->工具结果:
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

@数据类(frozen=True)
class 待派发:
    '策略与守卫都放行，等派发函数体'
    执行:工具执行

    @重载运算符('>>')
    def 推进(自身,下一站:object)->object:
        '把待派发的执行推进下一站。下一站须实现 接收()'
        return 下一站(自身)

@数据类(frozen=True)
class 已落定:
    '已经有结果。须后执行 决定还要不要跑有序后执行'
    执行:工具执行
    结果:工具结果
    须后执行:bool=False

    @重载运算符('>>')
    def 推进(自身,下一站:object)->object:
        '把已落定的执行推进下一站。下一站按 须后执行 自行决定还要不要跑后执行'
        return 下一站(自身)

class 预执行决策:
    '派发前策略决定。四个变体里只有放行需要写回瀑布，其余三个只从瀑布收进来'
    @staticmethod
    def 补缺理由(文本值:str)->str:
        '拒绝理由为空串时用默认拒绝句'
        return 文本值 if len(文本值)>0 else '工具调用被拒绝'

    @classmethod
    def 解析(类,候选:object)->预执行允许|预执行取消|预执行拒绝|预执行询问:
        '把 tools/pre-execute 交回的决定字典收成对象；种类不认识就抛错'
        return 字段要求工具.解析联合(预执行允许|预执行取消|预执行拒绝|预执行询问,候选,工具错误,'tools/pre-execute 决策')

@解析数据类(错误=工具错误)
class 预执行允许(预执行决策):
    '策略放行，继续派发'
    种类:str=字段(键名='kind',固定为='allow')

@解析数据类(错误=工具错误)
class 预执行拒绝(预执行决策):
    '策略拒绝；理由给模型看，信息进错误身份'
    理由:str=字段(键名='reason',默认值='工具调用被拒绝',校验=预执行决策.补缺理由)
    信息:任意json|None=字段(键名='info',默认值=None)
    种类:str=字段(键名='kind',固定为='deny')

@解析数据类(错误=工具错误)
class 预执行取消(预执行决策):
    '派发前调用已被取消'
    种类:str=字段(键名='kind',固定为='cancel')

@解析数据类(错误=工具错误)
class 预执行询问(预执行决策):
    '需要人类批准；展示理由缺席时审批请求不带该键'
    理由:任意json|None=字段(键名='reason',默认值=None)
    展示理由:任意json|None=字段(键名='displayReason',默认值=None)
    种类:str=字段(键名='kind',固定为='ask')

class 后执行决策:
    '派发后策略决定。接受与拦截两个变体，字典只在瀑布边界出现'
    @classmethod
    def 从原始(类,候选:object)->后执行接受|后执行拦截:
        '把 tools/post-execute 交回的决定字典收成对象；种类不认识就抛错'
        if not isinstance(候选,dict):
            raise 工具错误('tools/post-execute 决策必须是 dict')
        种类=候选.get('kind')
        附加上下文=tuple(候选.get('additionalContexts') or ())
        if 种类=='block':
            return 后执行拦截(tuple(候选['feedback']),候选.get('info'),附加上下文)
        if 种类!='accept':
            raise 工具错误('tools/post-execute 决策非法：'+repr(种类))
        换值='value' in 候选
        换内容='content' in 候选
        if 换值 and 换内容:
            raise TypeError('tools/post-execute 接受决策不能同时替换 value 与 content')
        return 后执行接受(
            新值=候选.get('value') if 换值 else None,
            换值=换值,
            新内容=候选.get('content') if 换内容 else None,
            换内容=换内容,
            附加上下文=附加上下文,
        )

@解析数据类(错误=工具错误)
class 后执行接受(后执行决策):
    '策略接受结果。换值、换内容记的是线协议里那个键出现过，值本身可以为 None'
    新值:任意json|None=字段(键名='value',默认值=None)
    换值:bool=字段(默认值=False)
    新内容:任意json|None=字段(键名='content',默认值=None)
    换内容:bool=字段(默认值=False)
    附加上下文:tuple[任意json,...]=字段(键名='additionalContexts',默认值=())
    种类:str=字段(键名='kind',固定为='accept')

    def 转字典(自身)->dict:
        'tools/post-execute 内建决定的原键'
        return {'kind':'accept'}

@解析数据类(错误=工具错误)
class 后执行拦截(后执行决策):
    '策略把已派发结果换成失败，反馈内容直接成为错误结果的内容'
    反馈:tuple[任意json,...]=字段(键名='feedback')
    信息:任意json|None=字段(键名='info',默认值=None)
    附加上下文:tuple[任意json,...]=字段(键名='additionalContexts',默认值=())
    种类:str=字段(键名='kind',固定为='block')
