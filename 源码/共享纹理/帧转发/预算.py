'''一条通道的帧数与字节预算。消费者共享窗口的字节预算。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['通道预算','预算超限错误']


class 预算超限错误(Exception):
    '一帧超出通道预算'
    def __init__(自身,消息:str):
        '记下原因'
        super().__init__(消息)
        自身.code='FRAME_BUDGET_EXCEEDED'


@数据类(frozen=True)
class 通道预算:
    '一条通道允许的最大帧尺寸与在途帧数'
    最大帧宽:int
    最大帧高:int
    最大在途帧:int

    def 校验帧(自身,宽:int,高:int):
        '检查一帧是否在预算内'
        if 宽<=0 or 高<=0:
            raise 预算超限错误(f'帧尺寸必须为正：{宽}x{高}')
        if 宽>自身.最大帧宽 or 高>自身.最大帧高:
            raise 预算超限错误(
                f'帧 {宽}x{高} 超过通道上限 {自身.最大帧宽}x{自身.最大帧高}',
            )
