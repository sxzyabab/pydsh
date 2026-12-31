'工作区身份的路径规范化'
from __future__ import annotations
lazy import os
__all__=['路径规范化工具']

class 路径规范化工具:
    '把工作区路径收成 realpath 规范形式'

    @staticmethod
    def 规范化真实路径(路径:str)->str:
        '经 realpath 规范化目录路径；不存在路径以原始错误拒绝'
        return os.path.realpath(路径)
