from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...约定.聊天可见性 import 聊天可见性
lazy from ...约定.组树 import 组树位置
lazy from ..节点工厂 import 聊天节点工具

@数据类(frozen=True)
class 呈现位:
    '排序用的呈现锚、排序秩和原来的锚'
    呈现锚:object
    排序秩:int
    原锚:object

__all__=['快照排序']


class 快照排序:
    '可见节点的排序：开口输入在前，过程控制夹在中间，其余保持原锚'
    @staticmethod
    def 回合状态(位置:object)->object:
        '回合或步骤位置上的回合状态'
        if isinstance(位置,dict) and 位置.get('kind') in ('turn','step'):
            回合=位置.get('turn') if isinstance(位置.get('turn'),dict) else {}
            return 回合.get('status')
        return None

    @staticmethod
    def 过程输入变了(先前:object,其后:dict,结构:bool)->bool:
        '结构、回合状态、过程数据或回答步变了就要重算呈现'
        if 结构 or 先前 is None:
            return True
        if 快照排序.回合状态(先前.get('location'))!=快照排序.回合状态(其后.get('location')):
            return True
        if 先前.get('kind')=='turn-process' and 其后.get('kind')=='turn-process':
            return 先前.get('data') is not 其后.get('data')
        先前数据=先前.get('data')
        其后数据=其后.get('data')
        return (
            先前.get('kind')=='assistant-step'
            and 其后.get('kind')=='assistant-step'
            and isinstance(先前数据,dict)
            and isinstance(其后数据,dict)
            and 先前数据.get('step')!=其后数据.get('step')
        )

    @staticmethod
    def 回合过程呈现表(节点表:list)->dict:
        '可见节点上的控制锚和最早过程锚'
        #先记下每个回合的过程控制节点
        呈现={}
        for 节点 in 节点表:
            数据=节点.get('data') if isinstance(节点,dict) else None
            if isinstance(节点,dict) and 节点.get('kind')=='turn-process' and isinstance(数据,dict):
                回合=数据.get('turn')
                当前=dict(呈现.get(回合) or {})
                当前['control']=节点
                呈现[回合]=当前

        #开口输入取不晚于控制锚的最晚锚，其余过程取最早锚
        for 节点 in 节点表:
            if not isinstance(节点,dict):
                continue
            位置=节点.get('location') if isinstance(节点.get('location'),dict) else {}
            if 位置.get('kind') not in ('turn','step'):
                continue
            回合体=位置.get('turn') if isinstance(位置.get('turn'),dict) else {}
            回合=回合体.get('turn')
            当前=dict(呈现.get(回合) or {})
            控制=当前.get('control')
            控制数据=控制.get('data') if isinstance(控制,dict) else None
            控制锚=控制数据.get('controlAnchorSeq') if isinstance(控制数据,dict) else None
            起点=回合体.get('start') if isinstance(回合体.get('start'),dict) else None
            if 组树位置.在该层或更外(节点,'input') and 控制锚 is not None and (控制锚==(起点.get('seq') if isinstance(起点,dict) else None) or 聊天节点工具.锚序号(节点)<控制锚):
                已有=当前.get('openingInputAnchor')
                当前['openingInputAnchor']=聊天节点工具.锚序号(节点) if 已有 is None else max(已有,聊天节点工具.锚序号(节点))
                呈现[回合]=当前
                continue
            if 组树位置.在该层或更外(节点,'turn'):
                continue
            已有=当前.get('earliestProcessAnchor')
            当前['earliestProcessAnchor']=聊天节点工具.锚序号(节点) if 已有 is None else min(已有,聊天节点工具.锚序号(节点))
            呈现[回合]=当前
        return 呈现

    @staticmethod
    def 呈现位置(节点:dict,呈现表:dict)->呈现位:
        '开口输入在前，过程控制夹在中间，其余保持原锚'
        位置=节点.get('location') if isinstance(节点.get('location'),dict) else {}
        if 位置.get('kind') not in ('turn','step'):
            return 呈现位(呈现锚=聊天节点工具.锚序号(节点),排序秩=0,原锚=聊天节点工具.锚序号(节点))
        回合体=位置.get('turn') if isinstance(位置.get('turn'),dict) else {}
        呈现=呈现表.get(回合体.get('turn'))
        if 呈现 is None:
            return 呈现位(呈现锚=聊天节点工具.锚序号(节点),排序秩=0,原锚=聊天节点工具.锚序号(节点))
        开口=呈现.get('openingInputAnchor')
        if 开口 is not None and 聊天节点工具.锚序号(节点)<开口 and not 组树位置.在该层或更外(节点,'turn'):
            return 呈现位(呈现锚=开口,排序秩=2,原锚=聊天节点工具.锚序号(节点))
        控制=呈现.get('control')
        if isinstance(控制,dict) and 节点.get('key')==控制.get('key'):
            if 开口 is None:
                最早=呈现.get('earliestProcessAnchor')
                return 呈现位(呈现锚=最早 if 最早 is not None else 聊天节点工具.锚序号(节点),排序秩=-1,原锚=聊天节点工具.锚序号(节点))
            return 呈现位(呈现锚=开口,排序秩=1,原锚=聊天节点工具.锚序号(节点))
        return 呈现位(呈现锚=聊天节点工具.锚序号(节点),排序秩=0,原锚=聊天节点工具.锚序号(节点))

    @staticmethod
    def 有序可见聊天节点(节点表:list)->list:
        '可见节点按呈现锚排序。开口输入在过程候选前面，合成控制夹在中间'
        可见=[节点 for 节点 in 节点表 if isinstance(节点,dict) and 聊天可见性.是可见(节点)]
        呈现=快照排序.回合过程呈现表(可见)

        def 键(节点:dict)->tuple:
            '呈现锚、排序秩、原锚、键'
            位=快照排序.呈现位置(节点,呈现)
            return (位.呈现锚,位.排序秩,位.原锚,节点.get('key') or '')

        可见.sort(key=键)
        return 可见

