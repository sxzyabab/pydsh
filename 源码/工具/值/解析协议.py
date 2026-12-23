'规格类协议：原始值 >> 规格类 时，交给类自己的 从原始 方法解析'
from __future__ import annotations

__all__=['解析元类']

class 解析元类(type):
    '规格类协议：原始值 >> 规格类 时，交给类自己的 从原始 方法解析'
    def __rrshift__(类,原始:object)->object:
        '把原始值转给规格类自己的解析入口'
        return 类.从原始(原始)
