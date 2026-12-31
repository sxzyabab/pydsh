'''模块自有的诊断词汇，以及把记录转给宿主日志器的桥。记录不含完整配置、地址与原始错误'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
__all__=['桥接日志']
if 仅类型检查:
    from ...依赖.cordis import 日志器

class 桥接日志:
    '按记录自带的级别转给宿主日志器。自身不提供文件落盘与轮转'
    def __init__(自身,日志器:日志器):
        '日志器是插件拥有方交来的日志门面'
        自身._日志器=日志器

    def 写入(自身,记录:dict):
        '级别只有 info、warn、debug 三种，其余按 info 发'
        级别=记录['level']
        if 级别=='warn':
            自身._日志器.警告('远程配置: %o',记录)
        elif 级别=='debug':
            自身._日志器.调试('远程配置: %o',记录)
        else:
            自身._日志器.信息('远程配置: %o',记录)
