'计量服务与上下文分解共用的固定密度启发式'
from __future__ import annotations
lazy from math import ceil as 上取整

lazy from ....基础设施.通用工具 import 紧凑json编码

__all__=['计价工具']

每令牌字符数=4
块开销=4
角色开销=4


class 计价工具:
    '按固定密度给内容块、消息、系统提示词与工具模式定价'
    @staticmethod
    def 结构块(结构块:dict)->int:
        '有类型计价臂之外的结构 JSON 价格。图片引用不计 offloaded，占位由路由计价负责'
        if 结构块['type']=='image':
            计价块={字段名:字段值 for 字段名,字段值 in 结构块.items() if 字段名!='offloaded'}
        else:
            计价块=结构块
        return 块开销+上取整(len(紧凑json编码(计价块))/每令牌字符数)

    @staticmethod
    def 内容(块列表:list)->int:
        '按固定密度逐块计价内容列表'
        令牌数=0
        for 内容块 in 块列表:
            种类=内容块['type']
            if 种类=='text' or 种类=='reasoning':
                令牌数+=上取整(len(内容块['text'])/每令牌字符数)+块开销
            elif 种类=='tool-call':
                令牌数+=上取整(len(内容块['name'])/每令牌字符数)
                令牌数+=上取整(len(内容块['arguments'])/每令牌字符数)
                令牌数+=块开销
            else:
                令牌数+=计价工具.结构块(内容块)
        return 令牌数

    @staticmethod
    def 系统消息(消息:dict)->int:
        '计价已渲染系统提示词。适配器把它当成纯文本，没有逐块开销；空内容是 0'
        内容=消息['content']
        if len(内容)==0:
            return 0
        字符数=0
        for 内容块 in 内容:
            if 内容块['type']=='text':
                字符数+=len(内容块['text'])
            else:
                字符数+=len(紧凑json编码(内容块))
        return 上取整(字符数/每令牌字符数)+角色开销

    @staticmethod
    def 消息(消息:dict)->int:
        '启发式计价一条模型可见消息。系统角色走系统提示词计价'
        if 消息['role']=='system':
            return 计价工具.系统消息(消息)
        return 计价工具.内容(消息['content'])+角色开销

    @staticmethod
    def 工具模式(请求信封:object)->int:
        '计价规范请求信封里的工具模式。系统提示词是表面节点，不在这里'
        if 请求信封 is None or 'tools' not in 请求信封:
            return 0
        工具=请求信封['tools']
        if len(工具)==0:
            return 0
        return 上取整(len(紧凑json编码(工具))/每令牌字符数)+块开销
