'会话事件信封：一条事件的不可变形态。线协议键只出现在两个转换入口'
from __future__ import annotations
lazy from ....工具.值 import 解析数据类,字段,任意json
lazy from ..异常 import 会话错误

__all__=['会话事件']

@解析数据类(错误=会话错误,相等=False)
class 会话事件:
    '''一条会话事件。

    按对象同一性认一条：序号已经唯一，按值相等会给整棵数据做深比较
    '''
    类型:str=字段(键名='type',最小长度=1)
    序号:int=字段(键名='seq',最小值=0)
    时间戳:int=字段(键名='time',最小值=0)
    数据:任意json=字段(键名='data')
    可忽略:bool=字段(键名='ignorable',默认值=False)
    表面操作:任意json|None=字段(键名='surfaceOp',默认值=None)
    来源:tuple[任意json,...]|None=字段(键名='sourceEventSeqs',默认值=None)

    @classmethod
    def 从原始(类,原始:dict)->会话事件:
        '从线上字典解析并校验成实例'
        return 类.解析(原始)
