'设备中心的配置、识别策略与空拆除'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from contextvars import ContextVar as 上下文变量
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.超时 import 定时器延迟上限毫秒

__all__=[
    '主机标识变量','设备中心配置','识别策略','拆除工具',
]

主机标识变量=上下文变量('设备中心主机标识',default=None)#同一进程里目录重载后仍沿用同一主机标识


class 设备中心配置(BaseModel):
    '设备中心的目录容量与轮询间隔。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    认浏览器配置:bool=Field(
        True,alias='browserProfileRecognition',description='是否按浏览器配置识别设备')
    最大设备数:int=Field(256,alias='maxDevices',ge=1,description='目录行数上限')
    轮询毫秒:int=Field(
        2000,alias='pollIntervalMs',ge=100,le=定时器延迟上限毫秒,description='在线状态轮询间隔')


class 识别策略:
    '当前生效的识别来源。同一时刻只允许一个'
    __slots__=('来源','核验')

    def __init__(自身,来源:str,核验:可调用|None):
        '核验是可选的可调用，交回来源内的稳定键或 None'
        自身.来源=来源
        自身.核验=核验


class 拆除工具:
    '登记失败时交出的空拆除器'
    @staticmethod
    def 空动作():
        '什么也不做的拆除器'
        return None
