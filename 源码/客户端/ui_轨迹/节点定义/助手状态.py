'一步助手的状态折叠：流式块、用量、计时与定稿'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,replace as 替换字段
lazy from ....模型后端.llm import 助手流工具#定稿流的首 token
lazy from ..支撑.轨迹记录 import 轨迹用量,助手块,文本块,思考块,工具调用块
lazy from .轨迹表投影 import 轨迹投影工具

__all__=[
    '重试事实','助手状态','边界判定',
]


@数据类(frozen=True)
class 重试事实:
    '一次被丢掉正文的重试：消息、第几次、上限、延迟与码'
    消息:str=''
    次数:object=None
    上限:object=None
    延迟毫秒:object=None
    码:str|None=None


@数据类(frozen=True)
class 助手状态:
    '一步助手从开始到定稿的全部事实。块列表按流式下标留空位'
    回合:object=None
    步号:object=None
    起始序号:object=None
    起始时间:object=None
    已开始:bool=False
    块列:tuple=()
    可见块数:int=0
    首可见序号:object=None
    首可见时间:object=None
    首令牌时间:object=None
    定稿:object=None
    用量:轨迹用量|None=None
    重试:重试事实|None=None
    步结束:object=None

    @classmethod
    def 起始(类,回合:object,步号:object,起始序号:object,起始时间:object,已开始:bool)->助手状态:
        '一步助手的空状态'
        return 类(
            回合=回合,步号=步号,起始序号=起始序号,起始时间=起始时间,
            已开始=已开始,
        )

    @staticmethod
    def 块可见(块:object)->bool:
        '工具调用不算可见正文；空文本也不算'
        return 块 is not None and 块.可见()

    def 压缩块列(自身)->tuple:
        '丢掉还没填上的空位'
        return tuple(块 for 块 in 自身.块列 if 块 is not None)

    def 有可见块(自身)->bool:
        '有正文、思考或图片，工具调用与空文本都不算'
        for 块 in 自身.块列:
            if 助手状态.块可见(块):
                return True
        return False

    def 换块(自身,下标:int,块:助手块|None)->助手状态:
        '把某个流式下标的块换掉，需要时补齐空位'
        块列=list(自身.块列)
        while len(块列)<=下标:
            块列.append(None)
        先前可见=助手状态.块可见(块列[下标])
        块列[下标]=块
        现在可见=助手状态.块可见(块)
        可见数=自身.可见块数-(1 if 先前可见 else 0)+(1 if 现在可见 else 0)
        return 替换字段(自身,块列=tuple(块列),可见块数=可见数)

    def 换用量(自身,用量:轨迹用量|None)->助手状态:
        '累加一份用量'
        return 替换字段(自身,用量=自身.用量.累加(用量) if 自身.用量 is not None else 用量)

    def 记首可见(自身,序号:object,时间:object)->助手状态:
        '可见块从无到有时记下第一次可见'
        if 自身.可见块数<=0 or 自身.首可见序号 is not None:
            return 自身
        return 替换字段(自身,首可见序号=序号,首可见时间=时间)

    def 记首令牌(自身,块:object,时间:object)->助手状态:
        '带模型输出的块第一次到达时记下首 token'
        if not 轨迹投影工具.是否令牌增量(块) or 自身.首令牌时间 is not None:
            return 自身
        return 替换字段(自身,首令牌时间=时间)

    def 带步结束(自身,匹配:dict)->助手状态:
        '记下这一步的结束匹配'
        return 替换字段(自身,步结束=匹配)

    def 记重试(自身,失败:dict,数据:dict)->助手状态:
        '重试丢掉本步正文，但留下首 token、用量与这次重试的事实'
        重试=重试事实(
            消息=失败.get('message') or '',
            次数=数据.get('retry'),
            上限=数据.get('maxRetries') if 数据.get('mode')=='normal' else None,
            延迟毫秒=数据.get('delayMs'),
            码=失败.get('code'),
        )
        return 助手状态(
            回合=自身.回合,步号=自身.步号,起始序号=自身.起始序号,
            起始时间=自身.起始时间,已开始=True,
            首令牌时间=自身.首令牌时间,用量=自身.用量,重试=重试,
        )

    def 更新块(自身,块:dict,序号:object,时间:object)->助手状态:
        '把一条流式块折进助手状态'
        类型=块.get('type')

        #usage 只累加用量，不改块列表
        if 类型=='usage':
            return 自身.换用量(轨迹用量.从提供方(块.get('usage')))

        #按块类型改对应下标；不认识的类型保持原状态
        下标=块.get('index') or 0
        先前=自身.块列[下标] if 下标<len(自身.块列) else None
        if 类型=='block-start':
            改=自身.换块(下标,助手块.空(块.get('blockType')))
        elif 类型=='text-delta':
            原文=先前.文本 if isinstance(先前,文本块) else ''
            改=自身.换块(下标,文本块(文本=原文+(块.get('text') or '')))
        elif 类型=='reasoning-delta':
            原文=先前.文本 if isinstance(先前,思考块) else ''
            改=自身.换块(下标,思考块(文本=原文+(块.get('text') or '')))
        elif 类型=='tool-call-delta':
            基=先前 if isinstance(先前,工具调用块) else 工具调用块()
            改=自身.换块(下标,工具调用块(
                调用标识=基.调用标识 or str(块.get('id') or ''),
                名称=块.get('name') if 块.get('name') is not None else 基.名称,
                参数原文=基.参数原文+(块.get('argumentsDelta') or ''),
            ))
        elif 类型=='block-end':
            改=自身.换块(下标,轨迹投影工具.转助手块(块.get('block') or {}))
        else:
            return 自身
        改=改.记首可见(序号,时间)
        return 改.记首令牌(块,时间)

    def 结算计时(自身,事件:dict)->助手状态:
        '这一步的首 token 以先到的为准'
        if 自身.首令牌时间 is not None:
            return 自身
        流=(事件.get('data') or {}).get('stream') or []
        return 替换字段(自身,首令牌时间=助手流工具.助手流首令牌时间(流))

    def 结算消息(自身,匹配:dict,事件:dict)->助手状态:
        '定稿消息替换块，并记下用量'
        数据=事件.get('data') or {}
        块列=轨迹投影工具.转助手块列表((数据.get('message') or {}).get('content') or ())
        可见=0
        for 块 in 块列:
            if 块.可见():
                可见+=1
        改=自身.结算计时(事件)
        return 替换字段(
            改,块列=块列,可见块数=可见,定稿=匹配,
            用量=轨迹用量.从提供方(数据.get('usage')),
        )

    def 按需起始(自身,事件:dict)->助手状态:
        '还没开始过就从这条事件起一个未开始的状态'
        if 自身.已开始:
            return 自身
        数据=事件.get('data') or {}
        return 助手状态.起始(
            数据.get('turn'),数据.get('step'),事件.get('seq'),事件.get('time'),False,
        )

    def 回放(自身,匹配:dict)->助手状态:
        '没有现成状态时按一条匹配往后推'
        事件=匹配.get('event') or {}
        类型=事件.get('type')
        数据=事件.get('data') or {}
        if 类型=='assistant/live-chunk':
            return 自身.按需起始(事件).更新块(数据.get('chunk') or {},事件.get('seq'),事件.get('time'))
        if 类型=='assistant/attempt':
            return 自身.按需起始(事件).结算计时(事件)
        if 类型=='assistant/message':
            return 自身.按需起始(事件).结算消息(匹配,事件)
        if 类型=='step/end':
            return 自身.带步结束(匹配)
        return 自身


class 边界判定:
    '步或回合已经关上时的结束点。助手与工具两条定义共用'
    @staticmethod
    def 找(上下文:dict)->dict|None:
        '先看状态里的步结束匹配，再看起点与最后一条匹配的位置'
        状态=上下文.get('state')
        步结束=None if 状态 is None else 状态.步结束
        if (步结束.get('event') or {}).get('type')=='step/end':
            return 步结束.get('event')
        起点=上下文.get('start') or {}
        匹配列表=上下文.get('matches') or []
        位置=起点.get('location')
        if 位置 is None and len(匹配列表)>0:
            位置=(匹配列表[-1] or {}).get('location')
        return 边界判定.按位置(位置)

    @staticmethod
    def 按位置(位置:object)->dict|None:
        '已关的步或回合带的结束事件；都开着时是 None'
        if isinstance(位置,dict) and 位置.get('kind')=='step' and isinstance(位置.get('step'),dict) and 位置['step'].get('status')=='closed':
            return 位置['step'].get('end')
        if isinstance(位置,dict) and 位置.get('kind') in ('step','turn') and isinstance(位置.get('turn'),dict) and 位置['turn'].get('status')=='closed':
            return 位置['turn'].get('end')
        return None
