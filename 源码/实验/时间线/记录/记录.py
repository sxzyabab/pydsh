'记录层共用的标识生成、版本校验与回放策略'
from __future__ import annotations
lazy import re,uuid
lazy from collections.abc import Callable as 可调用
lazy from ....工具.值 import json值工具
lazy from ..异常 import 记录无效

__all__=[
    '状态表','优先级表','进度分段','检查点字节','记录工具',
]

状态表=('pending','active','paused','blocked','done','retired')
优先级表=('P0','P1','P2','P3')
进度分段=('done','active','pending','blocked')
检查点字节=2*1024*1024
笔记旧式=re.compile(r'note-[0-9a-f]{16}\Z')
时间上限=8640000000000000


class 记录工具:
    '标识生成、记录版本校验与回放策略'
    @staticmethod
    def 新建标识(种类:str,十六进制:str|None=None)->str:
        '对齐任务作业的标识。调用方给了摘要时，重试新建同一棵树'
        if 十六进制 is None:
            十六进制=uuid.uuid4().hex
        return 种类+'-'+十六进制[:16]

    @staticmethod
    def 校验版本(数据:dict):
        '插件记录版本固定为 1'
        if 数据.get('version')!=1:
            raise 记录无效('记录版本必须是 1')

    @staticmethod
    def 同样(甲:object,乙:object)->bool:
        '结构比较两份线路值。历史只在语义变了时追加'
        return json值工具.深相等json(甲,乙)

    @staticmethod
    def 尝试(校验:可调用,值:object)->object|None:
        '''回放遇到坏记录就当没这条。

        写入路径仍走会抛错的校验；这里只用于把已存的坏记录折过投影，
        坏记录被跳过而不让整条投影失败。'''
        try:
            return 校验(值)
        except 记录无效:
            return None
