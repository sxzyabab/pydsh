'保存一次溢出，以及存好之后交给模型的引用'
lazy from dataclasses import dataclass as 数据类

__all__=['溢出来源','保存请求','溢出引用']

@数据类(frozen=True)
class 溢出来源:
    '这次溢出是谁产生的。只作记录，不是访问控制'
    标签:str
    工具名:str|None=None
    调用标识:object=None
    种类:str|None=None
    会话标识:str|None=None

@数据类(frozen=True)
class 保存请求:
    '交给溢出存储的全文'
    会话标识:str
    建议名:str
    内容:str
    来源:溢出来源

@数据类(frozen=True)
class 溢出引用:
    '已保存的产物。定位器不透明，检索提示告诉模型怎么再读'
    定位器:str
    字节数:int
    检索提示:str
