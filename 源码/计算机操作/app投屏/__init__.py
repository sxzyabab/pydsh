'''通过桌面共享纹理预览会话智能体选定的应用窗口。

有窗口目标的已授权计算机操作会打开或再次访问所属文档的预览。预览浮在应用之上，
位于对话框、菜单和提示之下。桌面缺失时不启动预览。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy import uuid
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from .类型 import (
    投屏客户端配置,投屏标识,投屏窗口,投屏媒体,投屏覆盖层,投屏失败,投屏状态,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['投屏插件','投屏服务','投屏状态','投屏窗口','投屏媒体','投屏覆盖层','投屏失败','投屏配置']


class 投屏配置(BaseModel):
    '投屏的时序与帧率。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    空闲超时毫秒:int=Field(30000,alias='idleTimeoutMs',gt=0,description='没有观看者多久后停投屏')
    轮末超时毫秒:int=Field(60000,alias='turnEndTimeoutMs',gt=0,description='轮次结束后多久停投屏')
    帧率:int=Field(2,alias='frameRate',gt=0,description='每秒投几帧')


class 投屏服务(服务):
    '一次会话的活投屏。每份文档一条状态，桌面缺失时不启动'

    def __init__(自身,上下文:上下文,配置值:投屏配置):
        '登记服务'
        super().__init__(上下文,'appCast')
        自身.配置=配置值
        自身._状态={}#投屏标识到状态
        自身._锁=threading.Lock()
        自身._订阅方={}

    def 客户端配置(自身)->投屏客户端配置:
        '发布给客户端的订阅时序'
        return 投屏客户端配置()

    def 开始(自身,应用名:str,标题:str,宽:int,高:int)->投屏状态:
        '''为一份文档开始投屏，交回初始状态。

        桌面不提供帧接收器时以 capture-unavailable 失败。'''
        帧转发=自身.ctx.获取服务('frameForwarding',False)
        标识=投屏标识(str(uuid.uuid4()))
        if 帧转发 is None or not 帧转发.能力().支持:
            原因='当前宿主不提供原生帧接收器' if 帧转发 is None else (帧转发.能力().原因 or '未知原因')
            状态=投屏状态(
                标识,False,'failed',
                失败=投屏失败('capture-unavailable',原因),
            )
            自身._记下(状态)
            return 状态
        通道,渲染端=帧转发.通道()
        状态=投屏状态(
            标识,True,'streaming',
            窗口=投屏窗口(应用名,标题,宽,高),
            媒体=投屏媒体(通道.接收标识),
        )
        自身._记下(状态)
        return 状态

    def 再次访问(自身,标识:str)->投屏状态|None:
        '再次访问一份已打开的文档，刷新它的空闲时限'
        with 自身._锁:
            状态=自身._状态.get(标识)
        return 状态

    def 设覆盖层(自身,标识:str,覆盖层:tuple):
        '替换这次投屏的覆盖层。不替换被投屏的视频'
        with 自身._锁:
            状态=自身._状态.get(标识)
            if 状态 is None:
                return
            下一=投屏状态(
                状态.标识,状态.活动,状态.状态名,状态.窗口,状态.媒体,
                覆盖层,状态.失败,
            )
            自身._状态[标识]=下一
        自身._发布(下一)

    def 关闭(自身,标识:str):
        '关闭这次投屏。该窗口在本会话中不再重新显示'
        with 自身._锁:
            状态=自身._状态.pop(标识,None)
        if 状态 is None:
            return
        帧转发=自身.ctx.获取服务('frameForwarding',False)
        if 帧转发 is not None and 状态.媒体 is not None:
            帧转发.关闭通道(状态.媒体.接收标识)
        自身._发布(投屏状态(状态.标识,False,'failed',失败=投屏失败('capture-failed','已关闭')))

    def 列出(自身)->tuple:
        '当前活投屏'
        with 自身._锁:
            return tuple(自身._状态.values())

    def _记下(自身,状态:投屏状态):
        '记下状态并发布'
        with 自身._锁:
            自身._状态[状态.标识]=状态
        自身._发布(状态)

    def _发布(自身,状态:投屏状态):
        '把状态推给订阅方'
        with 自身._锁:
            订阅方=list(自身._订阅方.values())
        for 回调 in 订阅方:
            回调(状态)


class 投屏插件:
    '在宿主组合上挂载投屏服务'
    Config=投屏配置

    def __init__(自身,上下文:上下文,配置值:投屏配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记服务'
        自身.上下文.appCast=投屏服务(自身.上下文,自身.配置值)


default=投屏插件
