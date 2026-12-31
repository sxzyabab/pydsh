'共享纹理渲染桥词汇：展示文档借到的帧，用完后必须释放'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类

__all__=['共享纹理帧租约']

#上游这个文件是宿主与界面两半边共用的词表，另有两个接口是桌面壳注入的
#JS 对象（渲染器纹理桥与宿主全局槽位）。本仓库界面由 pywebbridge 同进程
#绘制且体系正在重写，现在不接新的界面包，那两个接口没有对应物

@数据类
class 共享纹理帧租约:
    '帧按 VideoFrame 记成不透明对象，元数据可空，释放后才归还纹理'
    纹理帧:object
    元数据:object
    释放:可调用
