#AGENTS#
#禁止修改此文件
#AGENTS#
from abc import ABC,abstractmethod
from typing import Iterable

'''
所有哈希一律使用纯小写十六进制字符串
行为未提及的向字典看齐
'''

class 对象存储(ABC):
    def 打开(数据库,哈希:str):
        '打开对应的只读文件流'
        raise NotImplementedError('该数据库尚未实现此操作')

    def 新建(数据库):
        '新建一个对象,并返回一个读写句柄'
        raise NotImplementedError('该数据库尚未实现此操作')

    @abstractmethod
    def 读取(数据库,键:str):
        '读取对象的数据'

    @abstractmethod
    def 写入(数据库,键,字节):
        '原子写入对象'

    @abstractmethod
    def 存在(数据库,键:str)->bool:
        ...

    @abstractmethod
    def 删除(数据库,键:str)->bool:
        '返回删除前,该对象是否存在'

    @abstractmethod
    def 元数据(数据库,键:str):
        ...

    @property
    @abstractmethod
    def 总字节数(self):
        ...

    @property
    @abstractmethod
    def 总文件数(self):
        ...

    @abstractmethod
    def 文件清单(self)->Iterable:
        '返回所有键'

    def __lshift__(self,kv:tuple[str,bytes]):
        return self.写入(kv[0],kv[1])

    def __rrshift__(self,kv:tuple[str,bytes]):
        return self.写入(kv[0],kv[1])

    def __contains__(self,k:str):
        return self.存在(k)

    def __getitem__(self,k:str):
        return self.读取(k)

    def __setitem__(self,k:str,v:bytes):
        return self.写入(k,v)

    def __delitem__(self,k:str):
        return self.删除(k)

    def __iter__(self):
        return self.文件清单()

    def __len__(self):
        return self.总文件数


class 内容寻址存储库(ABC):
    '使用sha256,数据以磁盘上的为权威,无中心数据管理'
    def 打开(数据库,哈希:str):
        '打开对应的只读文件流'
        raise NotImplementedError('该数据库尚未实现此操作')

    def 新建(数据库):
        '新建一个对象,并返回一个读写句柄'
        raise NotImplementedError('该数据库尚未实现此操作')

    @abstractmethod
    def 读取(数据库,哈希:str):
        '直接读取数据到内存'

    @abstractmethod
    def 写入(数据库,字节)->str:
        '直接原子写入数据到磁盘'

    @abstractmethod
    def 存在(数据库,哈希:str)->bool:
        '直接查盘上的文件'

    @abstractmethod
    def 删除(数据库,哈希:str)->bool:
        '直接删磁盘上的文件,返回该文件删除前是否存在'

    @abstractmethod
    def 元数据(数据库,哈希:str)->dict:
        '直接从磁盘上的文件获取'
        ...

    @property
    @abstractmethod
    def 总字节数(self):
        ...

    @property
    @abstractmethod
    def 总文件数(self):
        ...

    @abstractmethod
    def 文件清单(self)->Iterable:
        '返回所有文件的哈希列表'

    def __lshift__(self,字节):
        return self.写入(字节)

    def __rrshift__(self,字节):
        return self.写入(字节)

    def __contains__(self,哈希:str):
        return self.存在(哈希)

    def __getitem__(self,哈希:str):
        return self.读取(哈希)

    def __delitem__(self,哈希:str):
        return self.删除(哈希)

    def __iter__(self):
        return self.文件清单()

    def __len__(self):
        return self.总文件数

