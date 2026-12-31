'表面的谓词与事件派生消息。谓词四件被十余个包消费；事件数据校验在 校验.py 的事件校验工具里'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .类型 import 表面事件类型
if 仅类型检查:
    from .信封 import 会话事件

__all__=[
    '表面查询工具',
]

class 表面查询工具:
    '表面事件的谓词与派生消息。方法只读事件，不改任何状态'

    @staticmethod
    def 是否可进表面类型(类型:str)->bool:
        '某事件类型能否加入模型可见表面（对齐类型.表面事件类型）'
        return 类型 in 表面事件类型

    @staticmethod
    def 是否表面事件(事件:会话事件)->bool:
        '把事件收窄为带必需标记的可进表面事件'
        if 事件.类型 not in 表面事件类型:
            return False
        return 事件.表面操作 is not None

    @staticmethod
    def 是否追加表面事件(事件:会话事件)->bool:
        '把事件收窄为追加源表面事件'
        return 表面查询工具.是否表面事件(事件) and 事件.表面操作=='append'

    @staticmethod
    def 是否替换表面事件(事件:会话事件)->bool:
        '把事件收窄为表面替换'
        return 表面查询工具.是否表面事件(事件) and 事件.表面操作!='append'

    @staticmethod
    def 事件派生消息(事件:会话事件,投影消息:dict|None=None)->dict|None:
        '把单条事件投影成它派生出的 LLM 消息；不产出消息则为 None。调用方重建模型输入时传入同一前缀 foldSurface 的 projectedMessages；无该表则读原始事件内容'
        if 投影消息 is not None:
            if 事件.序号 in 投影消息:
                return 投影消息[事件.序号]
        if 事件.类型=='user/message':
            return 事件.数据
        if 事件.类型=='system/message' or 事件.类型=='developer/message' or 事件.类型=='assistant/message':
            消息=事件.数据['message']
            if len(消息['content'])==0:
                return None
            return 消息
        if 事件.类型=='tool/result':
            return 事件.数据['message']
        return None
