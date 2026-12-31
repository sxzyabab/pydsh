'图片省略消息投影：耐久选择的声明与纯回放解释'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.值 import 解析数据类,字段
lazy from .异常 import 图片省略错误
lazy from .投影消息 import 图片省略改写工具
if 仅类型检查:
    from ...内核.会话 import 会话事件

__all__=['图片省略投影']


@解析数据类(错误=图片省略错误)
class 省略目标:
    '一次省略决定命中的消息节点：事件序号与严格递增的图片出现下标'
    事件序号:int=字段(键名='seq',最小值=0)
    图片下标:tuple[int, ...]=字段(键名='imageIndexes',最小长度=1,元素最小值=0)

    def __post_init__(自身):
        '图片下标必须严格递增'
        前一个=-1
        for 下标 in 自身.图片下标:
            if 下标<=前一个:
                raise 图片省略错误('image/offload：imageIndexes 必须是严格递增的非负整数')
            前一个=下标


@解析数据类(错误=图片省略错误)
class 图片省略决策:
    '一次 image/offload 的耐久决定：命中的目标按请求顺序排列'
    目标:tuple[省略目标, ...]=字段(键名='targets',最小长度=1)

    def __post_init__(自身):
        '目标的事件序号不能重复'
        已见序号=set()
        for 目标 in 自身.目标:
            if 目标.事件序号 in 已见序号:
                raise 图片省略错误(f'image/offload：目标序号 {目标.事件序号} 重复')
            已见序号.add(目标.事件序号)

    def 投影消息(自身,上下文:dict)->dict:
        '''按目标顺序把选中的图片出现投影成已省略块，交回 事件序号 到消息 的表。

        目标必须指向当前表面上的 user/message 或 tool/result
        '''
        节点集=set(上下文['nodes'])
        事件表=上下文['events']
        基序号=上下文['baseSeq']
        派生消息=上下文['messages']
        消息表={}
        for 目标 in 自身.目标:
            序号=目标.事件序号
            if 序号 not in 节点集:
                raise 图片省略错误(f'image/offload：目标序号 {序号} 不是当前表面节点')
            来源=事件表[序号-基序号]
            来源类型=None if 来源 is None else 来源.类型
            if 来源类型!='user/message' and 来源类型!='tool/result':
                raise 图片省略错误('image/offload：target seq '+str(序号)+' 必须是 user/message 或 tool/result')
            消息=派生消息[序号] if 序号 in 派生消息 else None
            if 消息 is None:
                来源数据=来源.数据
                if 来源类型=='user/message':
                    消息=来源数据
                else:
                    消息=来源数据['message']
            消息表[序号]=图片省略改写工具.省略消息图片(消息,目标.图片下标)
        return 消息表


class 图片省略投影工具:
    '实时会话与离线回放共用的原子校验与重建'

    @staticmethod
    def 投影(事件:会话事件,上下文:dict)->dict:
        '校验一条 image/offload 事件并交回它投影出的消息表'
        return 图片省略决策.解析(事件.数据).投影消息(上下文)


图片省略投影={
    'type':'image/offload',
    'project':图片省略投影工具.投影,
}
