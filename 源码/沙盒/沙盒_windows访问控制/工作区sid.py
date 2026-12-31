'按工作区的写入身份：从规范工作区路径确定性推导的 `S-1-4-x-y` SID'
from __future__ import annotations
lazy import hashlib

class 写入SID工具:
    '按工作区的写入身份：从规范工作区路径确定性推导的 SID'

    @staticmethod
    def 工作区写入SID(工作区根:str)->str:
        '推导工作区的写入 SID（`S-1-4-x-y`；子权威 30 位）'
        摘要=hashlib.sha256(工作区根.encode('utf-8')).digest()
        第一=(int.from_bytes(摘要[0:4],'little')%(2**30-1))+1#30 位子权威，避开 0
        第二=(int.from_bytes(摘要[4:8],'little')%(2**30-1))+1
        return 'S-1-4-'+str(第一)+'-'+str(第二)

    @staticmethod
    def 临时写入SID(临时目录:str)->str:
        '推导私有临时目录的写入 SID；固定第三段与工作区 SID 域分离'
        摘要=hashlib.sha256(b'temp\0'+临时目录.encode('utf-8')).digest()#temp 前缀把域和路径隔开
        第一=(int.from_bytes(摘要[0:4],'little')%(2**30-1))+1
        第二=(int.from_bytes(摘要[4:8],'little')%(2**30-1))+1
        return 'S-1-4-'+str(第一)+'-'+str(第二)+'-1'
