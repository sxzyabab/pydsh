'共享请求投影几何'
from __future__ import annotations
lazy import math
lazy from .类型 import 投影尺寸
__all__=['请求投影工具']

class 请求投影工具:
    '在像素预算与长边约束下计算请求图像的投影尺寸'

    @staticmethod
    def 请求图像尺寸(宽:int,高:int,最大像素:int,最大宽:int|None=None,最大高:int|None=None)->投影尺寸:
        '在总像素预算内保持纵横比，向内取整。小图不放大'
        宽上限=宽 if 最大宽 is None else 最大宽
        高上限=高 if 最大高 is None else 最大高
        缩放=min(1.0,math.sqrt(最大像素/(宽*高)),宽上限/宽,高上限/高)
        if 缩放==1.0:
            return 投影尺寸(宽,高)
        if 宽>=高:
            投影宽=max(1,宽*缩放//1)
            投影高=max(1,round(投影宽*高/宽))
            while 投影宽*投影高>最大像素 and 投影宽>1:
                投影宽-=1
                投影高=max(1,round(投影宽*高/宽))
            return 投影尺寸(投影宽,投影高)
        投影高=max(1,高*缩放//1)
        投影宽=max(1,round(投影高*宽/高))
        while 投影宽*投影高>最大像素 and 投影高>1:
            投影高-=1
            投影宽=max(1,round(投影高*宽/高))
        return 投影尺寸(投影宽,投影高)

    @staticmethod
    def 长边尺寸(宽:int,高:int,长边:int)->投影尺寸:
        '短边四舍五入到最近像素。目标不小于源时原样返回'
        if 长边>=max(宽,高):
            return 投影尺寸(宽,高)
        if 宽>=高:
            return 投影尺寸(长边,max(1,round(长边*高/宽)))
        return 投影尺寸(max(1,round(长边*宽/高)),长边)
