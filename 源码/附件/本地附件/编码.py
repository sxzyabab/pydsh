'共享质量阶梯。候选先记下，真正编码时才执行'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from io import BytesIO
__all__=['图像编码质量阶梯','WEBP编码力度','栅格字节','耗尽编码','编码阶梯','编码首个不超限','阶梯编码']

图像编码质量阶梯=(85,75,60)
WEBP编码力度=0

@数据类(frozen=True)
class 栅格字节:
    '一次编码或直通得到的字节和尺寸'
    数据:bytes
    媒体类型:str
    宽度:int
    高度:int
    有alpha:bool=None

@数据类(frozen=True)
class 耗尽编码:
    '阶梯全部试过，只留下最小的那一档'
    最小:栅格字节

class 阶梯编码:
    '惰性质量阶梯上的一档。图像在构造时复制，避免各档互相改到'
    def __init__(自身,图像:object,媒体类型:str,质量:int):
        '质量是这一档的编码质量'
        自身.图像=图像.copy()
        自身.媒体类型=媒体类型
        自身.质量=质量

    def 运行(自身)->栅格字节:
        '按这一档的质量编码'
        缓冲=BytesIO()
        if 自身.媒体类型=='image/webp':
            自身.图像.save(缓冲,format='WEBP',quality=自身.质量,method=WEBP编码力度)
        else:
            自身.图像.save(缓冲,format='JPEG',quality=自身.质量)
        数据=缓冲.getvalue()
        return 栅格字节(数据,自身.媒体类型,自身.图像.width,自身.图像.height)

def 编码阶梯(已准备图像:object,有alpha:bool)->list:
    '有 alpha 用 WebP，否则用 JPEG。质量从高到低'
    媒体类型='image/webp' if 有alpha else 'image/jpeg'
    return [阶梯编码(已准备图像,媒体类型,质量) for 质量 in 图像编码质量阶梯]

def 编码首个不超限(尝试列表:list,最大字节:int)->栅格字节|耗尽编码:
    '按顺序试。第一档不超限就停，否则留下字节最少的一档'
    if len(尝试列表)==0:
        raise RuntimeError('图像编码至少需要一个候选')
    最小=尝试列表[0].运行()
    if len(最小.数据)<=最大字节:
        return 最小
    for 尝试 in 尝试列表[1:]:
        候选=尝试.运行()
        if len(候选.数据)<=最大字节:
            return 候选
        if len(候选.数据)<len(最小.数据):
            最小=候选
    return 耗尽编码(最小)
