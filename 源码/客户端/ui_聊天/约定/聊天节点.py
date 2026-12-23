from __future__ import annotations

__all__=['聊天节点契约']


class 聊天节点契约:
    '聊天工具节点根上的形状判定'
    @staticmethod
    def 是已结算工具(块:object)->bool:
        '工具根上带 kind 就是最终结果'
        return isinstance(块,dict) and 'kind' in 块

    @staticmethod
    def 是运行中工具(块:object)->bool:
        '工具根还没有最终结果'
        return not 聊天节点契约.是已结算工具(块)
