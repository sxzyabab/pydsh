'程序子调用并发上限。挂载与直接构造共用这一份校验，缺省沿用工具服务的默认值'
from __future__ import annotations
from ..工具 import 工具常量工具,工具错误
from ...工具.值 import 解析数据类,字段

__all__=('执行器配置',)#英文槽 Config 不进此表

@解析数据类(错误=工具错误)
class 执行器配置:
    '程序子调用并发上限。1 表示串行'
    最大并行子调用:int=字段(键名='maxParallelSubCalls',最小值=1)

    @classmethod
    def 从原始(类,数据:object=None)->执行器配置:
        '校验程序子调用并发：缺省十个，必须是正整数'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise TypeError('ptc 工具执行器的配置必须是对象')
        上限=None
        if 'maxParallelSubCalls' in 数据:
            上限=数据['maxParallelSubCalls']
        return 类(工具常量工具.解析并行上限(上限))

