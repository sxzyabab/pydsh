from abc import ABC,abstractmethod
from typing import Protocol

class 虚拟文件系统:
    根文件:虚拟文件
    def __init__(自身,服务类型:str,配置:any):
        match 服务类型:
            case "本机文件系统":
                ...
            case "内存文件系统":
                ...
            case 'url':
                ...
            case 'webdav':
                ...
            case 'ftp':
                ...
            case 'sftp':
                ...
            case 'smb':
                ...
            case 'nfs':
                ...
            case _:
                raise ValueError(f"不支持的服务类型: {服务类型}")

class 虚拟文件(ABC):
    @abstractmethod
    @property
    def 类型(自身)->str: #文件/文件夹
        ...
    @abstractmethod
    @property
    def 文件名(自身)->str:
        ...
    @abstractmethod
    @property
    def 拓展名(自身)->str:
        ...
    @abstractmethod
    @property
    def 父文件(自身)->虚拟文件:
        ...
    @abstractmethod
    @property
    def 路径(自身)->str:
        ...
    @abstractmethod
    @property
    def 路径分段(自身)->list[str]:
        ...
    @abstractmethod
    @property
    def 文件大小(自身)->int:
        ...
    @abstractmethod
    @property
    def 创建时间(自身)->float:
        ...
    @abstractmethod
    @property
    def 修改时间(自身)->float:
        ...

    @abstractmethod
    def 存在(自身)->bool:
        ...

    @abstractmethod
    def grep(自身)->list[虚拟文件]:
        ...

    @abstractmethod
    def glob(自身)->list[虚拟文件]:
        ...

    @abstractmethod
    def 删除(自身)->bool:
        ...

    @abstractmethod
    def 移动(自身,目标)->bool:
        ...

    @abstractmethod
    def 复制(自身,目标)->bool:
        ...

    @abstractmethod
    def 重命名(自身,新文件名)->bool:
        ...

    @abstractmethod
    def 读取文本(自身)->str:
        ...

    @abstractmethod
    def 写入文本(自身,文本)->bool:
        ...

    @abstractmethod
    def 读取字节(自身)->bytes:
        ...

    @abstractmethod
    def 写入字节(自身,字节)->bool:
        ...

    @abstractmethod
    def 遍历(自身)->list[虚拟文件]:
        ...

    @abstractmethod
    def 打开(自身,模式:str):
        ...

'''
文件=文件系统[文件子路径]
文件=文件系统/文件子路径
'''