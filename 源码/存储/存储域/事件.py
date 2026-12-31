'domain/changed 的载荷：一条已落盘变更的对象。操作是 put 或 deleted，全局槽的表和键都是空串'
lazy from dataclasses import dataclass as 数据类
__all__=['域变更']


@数据类(frozen=True)
class 域变更:
    '一条已落盘的域变更。操作 put 时值是新值，deleted 时值为 None'
    域名:str
    表:str
    键:str
    操作:str
    值:object=None
