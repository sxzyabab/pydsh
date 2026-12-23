'组合包配置登记键的拼法'
from __future__ import annotations
__all__=['配置账本键']

class 配置账本键:
    '组合包与行的配置登记键'

    @staticmethod
    def 行配置键(组合包:str,行标识:str)->str:
        '行配置登记键：包名#行 id，行 id 按组合包 patch 所写'
        return 组合包+'#'+行标识
