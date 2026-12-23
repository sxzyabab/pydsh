'共享纹理失败诊断，不含帧内容与原生句柄'
from __future__ import annotations
__all__=['共享纹理错误']

class 共享纹理错误(Exception):
    '认领已被占用、认领已结束或展示宿主不呈现共享纹理时抛出'
