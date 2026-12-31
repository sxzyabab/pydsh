'PDF 正文挂载后再加载渲染器'
from __future__ import annotations
lazy from .pdf体 import pdf体,pdf模型

__all__=['懒加载pdf体']
def 懒加载pdf体(属性:dict)->pdf模型:
    '在包内 PDF 块到达前悬挂；本地直接转调正文'
    return pdf体(
        属性.get('content'),
        属性.get('页签'),
        属性.get('存储'),
        属性.get('retainTab'),
    )
