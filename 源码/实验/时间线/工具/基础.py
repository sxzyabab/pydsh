'时间线工具共用的返回类型'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['文本输出','任务输出']


@数据类(frozen=True)
class 文本输出:
    '普通工具结果只有一段 content'
    内容:str

    def 转字典(自身)->dict:
        '写成线协议值'
        return {'content':自身.内容}


@数据类(frozen=True)
class 任务输出:
    '任务工具额外带一份给卡片的回执'
    内容:str
    回执:object

    def 转字典(自身)->dict:
        '写成线协议值'
        return {'content':自身.内容,'receipt':自身.回执}
