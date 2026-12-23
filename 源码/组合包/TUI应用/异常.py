'TUI 应用组合包的失败'
from __future__ import annotations
class TUI应用错误(Exception):
    'TUI 应用组合包失败'

class 界面错误(TUI应用错误):
    '终端不可用、尺寸非法或输入模式打不开'

class 样式错误(TUI应用错误):
    '未知样式名或非法列宽'
