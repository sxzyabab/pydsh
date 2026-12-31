'在收集继续时合并实时尾推送'
from __future__ import annotations
lazy import base64,threading
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .模式 import 线模式工具
lazy from .协议 import ssh请求对等
lazy from .远端端点 import 空模式
if 仅类型检查:
    from .流安全 import 认证流
    from ...子进程.本地子进程 import 输出收集器

__all__=['收集输出转发']

class 收集输出转发:
    '在收集继续时合并实时尾推送'
    def __init__(自身,套接字对象:认证流,收集器:输出收集器,最大字节:int):
        '用快照帧上限开一对等'
        自身.对等=ssh请求对等(套接字对象,套接字对象,线模式工具.输出快照帧上限(最大字节),1)
        自身.收集器=收集器
        自身._脏=False
        自身._已停=False
        自身._运行=None
        自身._锁=threading.Lock()
        def 已关(错误:object=None):
            '停止后续推送'
            自身._已停=True
        自身.对等.关闭回调.append(已关)

    def 提供(自身):
        '标记脏。空闲时另开线程冲刷，调用方不等快照回包'
        with 自身._锁:
            if 自身._已停:
                return
            自身._脏=True
            if 自身._运行 is not None:
                return
            自身._运行=threading.Event()
            要启动=True
        if 要启动:
            threading.Thread(target=自身._冲刷,daemon=True).start()

    def _冲刷(自身):
        '脏则推 snapshot，推完再看是否又脏，直到干净或停，然后置位完成事件'
        while True:
            with 自身._锁:
                if not (自身._脏 and not 自身._已停):
                    结束门=自身._运行
                    自身._运行=None
                    if 自身._脏 and not 自身._已停:#刚又脏了，接着用同一个事件
                        自身._运行=结束门
                        continue
                    if 结束门 is not None:
                        结束门.set()
                    return
                自身._脏=False#先清掉，推的过程中新来的尾会再标脏
            快照=自身.收集器.快照()
            try:
                自身.对等.请求('snapshot',{'tail':base64.b64encode(快照['bytes']).decode('ascii'),'totalBytes':快照['totalBytes']},空模式)
            except Exception:
                with 自身._锁:
                    自身._已停=True
                自身.对等.关闭()

    def 结束(自身):
        '再提供一次，等到冲刷结束再关对等'
        自身.提供()
        while True:#结束前可能又被标脏并重开
            with 自身._锁:
                结束门=自身._运行
            if 结束门 is None:
                break
            结束门.wait()
        自身.对等.关闭()
