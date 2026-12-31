'Office 工具结果交给模型时的文本和图像块'
from __future__ import annotations
__all__=[]

class 文档内容工具:
    '把缺失字体列表收成给模型看的一句说明'

    @staticmethod
    def 字体行(缺失字体:list)->str:
        '没有缺失字体就不加这一句'
        if len(缺失字体)==0:
            return ''
        return '\n未安装并已替换的字体：'+', '.join(缺失字体)+'。'
