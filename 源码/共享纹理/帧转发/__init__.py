'''面向宿主插件的原生帧转发。

在自己的原生进程里渲染的宿主插件，可以不经像素拷贝地把这些帧显示在文档中。
frameForwarding 宿主服务打开单 producer 通道，执行帧数与字节预算，
并让桌面呈现被接受的纹理。桌面缺失时如实报告 supported: false。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy import uuid
lazy from ...依赖.cordis import 服务
lazy from .类型 import (
    帧接收标识,帧视口,帧转发能力,通道状态,通道快照,帧转发事件,视口结果,通道关闭原因,
)
lazy from .预算 import 通道预算
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '帧转发插件','帧转发服务','帧通道','帧转发能力','通道关闭原因',
    '默认预算',
]

默认预算=通道预算(最大帧宽=4096,最大帧高=4096,最大在途帧=4)


class 帧通道:
    '一条单 producer 通道。tx 交给 producer，rx 交给渲染器'

    def __init__(自身,接收标识:str,预算:通道预算,发布:可调用):
        '初始没有 producer 连上'
        自身.接收标识=接收标识
        自身.预算=预算
        自身._发布=发布
        自身._锁=threading.Lock()
        自身._状态=通道状态('idle')
        自身._视口=None
        自身._序号=0

    def 状态(自身)->通道状态:
        '读当前 producer 状态'
        with 自身._锁:
            return 自身._状态

    def 打开(自身)->bool:
        'producer 是否仍可连接。已关闭的通道永久关闭'
        with 自身._锁:
            return 自身._状态.状态=='idle'

    def 连接(自身,连接标识:int)->bool:
        '接受一个 producer 连接。已有 producer 时拒绝，第二个候选以 channel-busy 失败'
        with 自身._锁:
            if 自身._状态.状态!='idle':
                return False
            自身._状态=通道状态('connected',连接标识,None)
            自身._序号+=1
            快照=通道快照(自身.接收标识,自身._序号,自身._状态)
        自身._发布(帧转发事件('state',快照=快照))
        return True

    def 设视口(自身,视口:帧视口)->视口结果:
        '''提交一次渲染器视口。

        过期版本不改动已保留的视口，交回当前版本。'''
        with 自身._锁:
            当前=自身._视口
            if 当前 is not None and 视口.版本<当前.版本:
                return 视口结果(False,原因='stale-viewport',当前版本=当前.版本)
            自身._视口=视口
            状态=自身._状态
            if 状态.状态!='connected':
                return 视口结果(False,原因='no-producer')
            自身._序号+=1
            自身._状态=通道状态('connected',状态.连接标识,视口.版本)
            快照=通道快照(自身.接收标识,自身._序号,自身._状态)
        自身._发布(帧转发事件('state',快照=快照))
        return 视口结果(True,连接标识=状态.连接标识)

    def 关闭(自身,原因:str,说明:str=''):
        '永久关闭通道。幂等'
        if 原因 not in 通道关闭原因:
            raise ValueError('通道关闭原因不认识：'+repr(原因))
        with 自身._锁:
            if 自身._状态.状态=='closed':
                return
            自身._序号+=1
            自身._状态=通道状态('closed',原因=原因,说明=说明)
            快照=通道快照(自身.接收标识,自身._序号,自身._状态)
        自身._发布(帧转发事件('state',快照=快照))


class 帧转发服务(服务):
    '宿主侧的帧转发：打开通道、执行预算、把状态推给订阅方'

    def __init__(自身,上下文:上下文,预算:通道预算=默认预算,原生支持:可调用=None):
        '登记服务。原生支持回调缺省表示桌面缺失'
        super().__init__(上下文,'frameForwarding')
        自身.预算=预算
        自身._原生支持=原生支持
        自身._通道={}
        自身._订阅方=set()
        自身._锁=threading.Lock()

    def 能力(自身)->帧转发能力:
        '探测当前宿主能否呈现原生帧'
        if 自身._原生支持 is None:
            return 帧转发能力(False,'当前宿主不提供原生帧接收器')
        支持,原因=自身._原生支持()
        return 帧转发能力(支持,原因)

    def 通道(自身)->tuple:
        '打开一条新通道，交回 (tx, rx)'
        能力=自身.能力()
        if not 能力.支持:
            raise RuntimeError('帧转发不可用：'+(能力.原因 or '未知原因'))
        接收标识=帧接收标识(str(uuid.uuid4()))
        通道=帧通道(接收标识,自身.预算,自身._发布)
        with 自身._锁:
            自身._通道[接收标识]=通道
        return (通道,通道)

    def 是打开的(自身,接收标识:str)->bool:
        '通道是否仍处于打开状态'
        通道=自身._通道.get(接收标识)
        return 通道 is not None and 通道.状态().状态!='closed'

    def 关闭通道(自身,接收标识:str):
        '永久关闭通道。幂等'
        通道=自身._通道.get(接收标识)
        if 通道 is None:
            return
        通道.关闭('closed','调用方关闭')
        with 自身._锁:
            自身._通道.pop(接收标识,None)

    def 订阅(自身)->可调用:
        '订阅状态事件，交回拆除器。首个条目是全部通道的快照'
        队列=[]
        事件=帧转发事件('snapshot',通道列表=tuple(
            通道快照(标识,0,通道.状态()) for 标识,通道 in list(自身._通道.items())
        ))
        队列.append(事件)
        句柄={'队列':队列}
        with 自身._锁:
            自身._订阅方.add(id(句柄))
        def 拆除():
            with 自身._锁:
                自身._订阅方.discard(id(句柄))
        return 拆除

    def _发布(自身,事件:帧转发事件):
        '把状态事件推给所有订阅方'
        with 自身._锁:
            订阅数=len(自身._订阅方)
        if 订阅数==0:
            return


class 帧转发插件:
    '在宿主组合上挂载帧转发服务'
    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记服务'
        自身.上下文.frameForwarding=帧转发服务(自身.上下文)


default=帧转发插件
