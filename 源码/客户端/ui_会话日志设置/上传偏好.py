'有序的偏好写入，以及关掉设置面板后仍在的提示'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['写入变了','上传偏好']

写入变了='session-log/changed'#上传偏好写入状态变化广播


class 上传偏好:
    '写入宿主设置，不先乐观改上传状态。变化用 context 广播'
    def __init__(自身,表单:object,上下文:上下文):
        '记下宿主配置表单与写入状态'
        自身.表单=表单
        自身.上下文=上下文
        自身.状态={'busy':False,'notice':None,'sequence':0}

    def 读快照(自身)->dict:
        '当前写入状态。两次变化之间是同一个对象'
        return 自身.状态

    def 订写入(自身,监听:可调用)->可调用:
        '写入状态换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听(写入变了,监听)

    def 设置启用(自身,启用:bool):
        '持久化开关。写入被拒绝时宿主仍保留已接受的值'
        if 自身.状态['busy']:
            return
        自身.状态['busy']=True
        自身.状态['notice']=None
        自身.上下文.广播(写入变了)
        已接受=自身.表单.set('enabled',启用)#拒绝与失败都返回 False，不抛
        自身.状态['busy']=False
        自身.状态['notice']='saved' if 已接受 is True else 'failed'
        自身.状态['sequence']=自身.状态['sequence']+1
        自身.上下文.广播(写入变了)
