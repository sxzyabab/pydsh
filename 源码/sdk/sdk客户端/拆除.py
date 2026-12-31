'本文件对应上游 dispose.ts：关标准输入，温和终止，强制终止，每步都有上限，只有进程真的退出才算拆除完成'
from __future__ import annotations
lazy import subprocess#超时异常的来源

__all__=['拆除工具']

class 拆除工具:
    '等子进程在上限内退出'

    @staticmethod
    def 是否限内退出(子进程:object,上限毫秒:int)->bool:
        '等到退出返回真；超时返回假。超时只表示没等到，进程可能还在，调用方必须继续升级'
        try:
            子进程.wait(timeout=上限毫秒/1000.0)
        except subprocess.TimeoutExpired:
            return False
        return True
