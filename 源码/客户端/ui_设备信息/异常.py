'设备信息界面的失败'
from __future__ import annotations
__all__=['设备信息错误','设备目录缺席错误']


class 设备信息错误(Exception):
    '设备信息界面自己的失败'
    def __init__(自身,消息:object,原因:object=None):
        '原因挂到 __cause__，日志里能追到上游'
        super().__init__(消息)
        if isinstance(原因,BaseException):
            自身.__cause__=原因


class 设备目录缺席错误(设备信息错误):
    '这一棵树没有挂设备中心的宿主服务'
