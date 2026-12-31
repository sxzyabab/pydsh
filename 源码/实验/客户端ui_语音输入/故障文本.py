'把采集或识别失败换成给人看的句子'
from __future__ import annotations
lazy from .异常 import 录制错误

__all__=['失败文本工具']


class 失败文本工具:
    '把采集或识别失败收成给人看的句子'

    @staticmethod
    def 失败文本(失败:object)->str:
        '录制失败直接用抛出时写好的句子，其余套进失败模板'
        if isinstance(失败,录制错误):
            return str(失败)
        if isinstance(失败,BaseException):
            消息=str(失败)
        else:
            消息=str(失败)
        return '语音识别失败：{message}'.replace('{message}',消息)#中文表 failed
