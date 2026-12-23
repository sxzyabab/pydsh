'设备中心的失败。错误码沿用上游 code，给调用方按码分支'
from __future__ import annotations
__all__=['设备中心错误','设备目录不可用错误','设备身份非法错误','设备重复登记错误']


class 设备中心错误(Exception):
    '设备目录拒绝一次登记、一次读取或一次登出'
    def __init__(自身,消息:str,错误码:str,详情:dict|None=None,原因:object=None):
        '错误码是上游 code 原文，详情里的键也是线路字段名'
        super().__init__(消息)
        自身.code=错误码
        自身.message=消息
        自身.详情={} if 详情 is None else 详情
        if isinstance(原因,BaseException):
            自身.__cause__=原因


class 设备目录不可用错误(设备中心错误):
    '目录已经拆掉，或调用方还没有可识别的设备'


class 设备身份非法错误(设备中心错误):
    '设备身份、识别键或属性值不满足目录约定'


class 设备重复登记错误(设备中心错误):
    '同一连接、同一条设备属性或同一个签发方被登记了两次'
