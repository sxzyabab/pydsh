'把取回的索引正文解码、解析并按格式 1 校验；调用线程等到解析结束'
from __future__ import annotations

__all__=['解析结算']

class 解析结算:
    '线程里的解析结果或异常'
    def __init__(自身):
        自身.结果=None
        自身.错误=None
