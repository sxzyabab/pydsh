'别的插件让某个会话的输入停下来的唯一入口'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['撰写器阻断登记表']


class 阻断源:
    '一个会话的阻断原因。由登记表推进，读方取快照'
    def __init__(自身):
        '起初没有阻断'
        自身.值=None

    def 读(自身)->object|None:
        '当前阻断'
        return 自身.值

    def 设(自身,阻断:object):
        '换一份阻断'
        自身.值=阻断


class 撰写器阻断登记表:
    '每个插件纤程一份。按会话存阻断原因，变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '空表'
        自身.上下文=上下文
        自身.存储表={}

    def set(自身,会话标识:str,阻断:object):
        '原因没变就不广播'
        仓=自身.取阻断(会话标识)
        当前=仓.读()
        当前原因=None if 当前 is None else 当前.get('reason')
        下一原因=None if 阻断 is None else 阻断.get('reason')
        if 当前原因==下一原因:
            return
        仓.设(阻断)
        自身.上下文.广播('conversation/composer-block-changed')

    def 取阻断(自身,会话标识:str)->阻断源:
        '没有就建一份来源'
        已有=自身.存储表.get(会话标识)
        if 已有 is not None:
            return 已有
        建=阻断源()
        自身.存储表[会话标识]=建
        return 建

    def forget(自身,会话标识:str):
        '会话走了就忘掉这份阻断'
        if 会话标识 in 自身.存储表:
            del 自身.存储表[会话标识]
