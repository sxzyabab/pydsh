from __future__ import annotations

__all__=[#仅中文公开名
    '聊天节点数据表','聊天节点种','助手聊天数据','定稿助手聊天数据','工具聊天数据',
    '手动压缩聊天数据','重试聊天数据','回合尾聊天数据','聊天节点工具',
]

聊天节点数据表={}#按渲染器 kind 登记载荷；其它模块向此表写入
聊天节点种=str#登记表键收窄为 string 的 kind
助手聊天数据=dict
定稿助手聊天数据=dict
工具聊天数据=dict
手动压缩聊天数据=dict
重试聊天数据=dict
回合尾聊天数据=dict


class 聊天节点工具:
    '聊天节点载荷的两种判断。块是跨包载荷，按 kind 键读'

    @staticmethod
    def 已结算工具(块:object)->bool:
        '有 kind 即为已结算的 tool-result。块为 dict'
        if 块 is None:
            return False
        return 'kind' in 块

    @staticmethod
    def 运行中工具(块:object)->bool:
        '未结算即运行中'
        return 聊天节点工具.已结算工具(块) is False

