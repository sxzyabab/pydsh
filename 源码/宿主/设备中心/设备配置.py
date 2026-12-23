'设备中心的配置校验、识别策略与空拆除'
from __future__ import annotations
from collections.abc import Callable as 可调用
from contextvars import ContextVar as 上下文变量
from ...工具.超时 import 定时器延迟上限毫秒
from .异常 import 设备身份非法错误
from .类型 import 设备中心配置

__all__=[
    '轮询毫秒下限','轮询毫秒缺省','设备行上限缺省','主机标识变量',
    '校验配置','识别策略','空动作',
]

轮询毫秒下限=100#轮询间隔的下限
轮询毫秒缺省=2000#默认轮询间隔
设备行上限缺省=256#不挂连接的行数上限

主机标识变量=上下文变量('设备中心主机标识',default=None)#同一进程里目录重载后仍沿用同一主机标识

def 校验配置(原始:dict|None=None)->设备中心配置:
    '缺席的键用默认值。布尔写成别的、数字越界都在这里拒绝'
    if 原始 is None:
        原始={}
    if type(原始) is not dict:
        raise 设备身份非法错误('设备中心配置必须是对象','DEVICE_HUB_INVALID_CONFIG')
    认浏览器配置=True
    if 'browserProfileRecognition' in 原始:
        认浏览器配置=原始['browserProfileRecognition']
    if type(认浏览器配置) is not bool:
        raise 设备身份非法错误('browserProfileRecognition 必须是布尔','DEVICE_HUB_INVALID_CONFIG')
    最大设备数=设备行上限缺省
    if 'maxDevices' in 原始:
        最大设备数=原始['maxDevices']
    if isinstance(最大设备数,bool) or not isinstance(最大设备数,int) or 最大设备数<1:
        raise 设备身份非法错误('maxDevices 必须是不小于 1 的整数','DEVICE_HUB_INVALID_CONFIG')
    轮询毫秒=轮询毫秒缺省
    if 'pollIntervalMs' in 原始:
        轮询毫秒=原始['pollIntervalMs']
    if (isinstance(轮询毫秒,bool) or not isinstance(轮询毫秒,int)
            or 轮询毫秒<轮询毫秒下限 or 轮询毫秒>定时器延迟上限毫秒):
        raise 设备身份非法错误(
            f'pollIntervalMs 必须是 {轮询毫秒下限} 到 {定时器延迟上限毫秒} 的整数',
            'DEVICE_HUB_INVALID_CONFIG')
    return 设备中心配置(认浏览器配置,最大设备数,轮询毫秒)

class 识别策略:
    '当前生效的识别来源。同一时刻只允许一个'
    __slots__=('来源','核验')

    def __init__(自身,来源:str,核验:可调用|None):
        '核验是可选的可调用，交回来源内的稳定键或 None'
        自身.来源=来源
        自身.核验=核验

def 空动作():
    '什么也不做的拆除器'
    return None
