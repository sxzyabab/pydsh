'从一个会话事件窗组装出的、与目标无关的会话状态'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['对话快照','空会话快照','会话阶段工具']


class 缺席视图:
    '没有装配器时交给组件的空视图面'
    def get(自身,键名:object)->object|None:
        '任何键都没有视图'
        return None

    def grouped(自身,键名:object)->object|None:
        '任何分组都没有条目'
        return None


@数据类(frozen=True)
class 对话快照:
    '一份会话的对话侧状态。视图面与活动目标对应上游那一份快照'
    视图面:object
    活动目标:tuple=()


空会话快照=对话快照(视图面=缺席视图())


class 会话阶段工具:
    '由会话生命周期与已登记目标的活动推出外壳阶段'

    @staticmethod
    def 会话阶段(会话:object,对话:对话快照)->str:
        '有活动目标或正在跑就是 active；提交过但还在等第一轮是 engaging；其余 blank'
        if len(对话.活动目标)>0 or 会话.正在运行:
            return 'active'
        if 会话.已经提交过 and not 会话.正在等第一轮:
            return 'active'
        if 会话.已经提交过:
            return 'engaging'
        return 'blank'

