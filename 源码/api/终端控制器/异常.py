'终端控制器的失败。同进程对象按类型分辨，不带码'
from __future__ import annotations
__all__=[
    '终端控制器错误','终端上限错误','终端不可用','终端控制拒绝',
    '终端视图错误','终端输出非法','终端控制器错误工具',
]

class 终端控制器错误(Exception):
    '终端控制器失败的基类。调用方用它把终端失败与别处失败分开'

class 终端上限错误(终端控制器错误):
    '会话里的终端名额已经用完'
    def __init__(自身,上限:int):
        '上限是这次拒绝时的 maxTerminals'
        super().__init__(f'已达到会话终端上限（{上限}）')
        自身.上限=上限

class 终端不可用(终端控制器错误,LookupError):
    '这个终端已经不在，或正在关闭。调用方丢掉这一路，不要再对同一个 id 操作'

class 终端控制拒绝(终端控制器错误):
    '输入写不进去。原因是确认帧上的 refusal，取值为 not-running 或 read-only'
    def __init__(自身,消息:str,原因:str):
        '原因原样放进确认帧，不另做一套码'
        super().__init__(消息)
        自身.原因=原因

class 终端视图错误(终端控制器错误):
    '客户端把这次失败标成产品键。问题是界面用的键，不是线路码'
    def __init__(自身,问题:str,消息:str|None=None):
        '没给消息时，消息就是产品键'
        if 消息 is None:
            消息=问题
        super().__init__(消息)
        自身.问题=问题

class 终端输出非法(终端视图错误,ValueError):
    '附着送来的帧对不上。消费循环要把它抛出去，不要收成输入失败'
    def __init__(自身,消息:str):
        '产品键固定为 invalidOutput'
        super().__init__('invalidOutput',消息)

class 终端控制器错误工具:
    '从任意失败里取出本包的终端控制器错误'
    @staticmethod
    def 取终端控制器错误(错误:object)->终端控制器错误|None:
        '已是本包失败则原样返回，否则 None'
        return 错误 if isinstance(错误,终端控制器错误) else None
