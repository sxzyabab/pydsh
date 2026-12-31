'模型请求用的确定性缓存图像：变体标识、派生与缓存'
from __future__ import annotations
lazy import math,os
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码,摘要十六进制
lazy from ..附件 import 附件标识工具
lazy from ..附件 import 附件错误
lazy from ..附件 import 请求图像附件,请求投影工具
lazy from ...工具.原子写入 import 原子发布工具,耐久档_完整
lazy from .图像 import 图片,图像编码质量阶梯,WEBP编码力度
if 仅类型检查:
    from ..附件 import 图像附件引用,图像请求目标,已存储图像,投影尺寸
__all__=['请求图像变换版本','请求图像缩放策略','请求图像缓存']

请求图像变换版本='request-image-v7'

@数据类(frozen=True)
class 请求图像缩放策略:
    '超限后缩小长边的控制'
    最小缩小因子:float
    字节余量:float


class 请求图像缓存:
    '拥有缓存根与缩放策略。变体标识由附件引用、目标与策略算出'
    def __init__(自身,根:str,缩放策略:请求图像缩放策略):
        '根是缓存目录，缩放策略参与变体身份'
        自身.根=根
        自身.缩放策略=缩放策略

    def 变体标识(自身,附件引用:图像附件引用,目标:图像请求目标)->object:
        '由附件标识、目标和缩放策略算出的身份'
        描述符=紧凑json编码({
            'transformVersion':请求图像变换版本,
            'attachmentId':附件引用.附件标识,
            'targetWidth':目标.宽度,
            'targetHeight':目标.高度,
            'maxImageBytes':目标.最大字节,
            'imageTargetBytes':目标.目标字节,
            'resize':{'minShrinkFactor':自身.缩放策略.最小缩小因子,'byteHeadroom':自身.缩放策略.字节余量},
            'encoding':{
                'webpQualities':list(图像编码质量阶梯),
                'webpEffort':WEBP编码力度,
                'jpegQualities':list(图像编码质量阶梯),
                'order':['alpha:webp','opaque:jpeg'],
                'colourspace':'srgb',
            },
        })
        return 附件标识工具.图像变体标识('sha256:'+摘要十六进制(描述符))

    def 读取(自身,已存储:已存储图像,目标:图像请求目标)->请求图像附件:
        '缓存命中就用缓存。原字节能直接当请求版本时不写缓存'
        if 目标.目标字节>目标.最大字节:
            raise 附件错误('图像请求 imageTargetBytes 不能超过 maxImageBytes')
        源=图片.探测(已存储.数据)
        变体标识=自身.变体标识(已存储.引用,目标)
        摘要=str(变体标识)[len('sha256:'):]
        路径=os.path.join(自身.根,'request-images',摘要[:2],摘要)
        缓存=自身._读缓存(路径,目标,源.有alpha)
        if 缓存 is not None:
            版本=缓存
        else:
            版本=自身._派生(源,目标)
            if 版本.数据 is not 已存储.数据:
                自身._写缓存(路径,版本.数据)
        return 请求图像附件(
            变体标识,已存储.引用,版本.数据,版本.媒体类型,len(版本.数据),
            版本.宽度,版本.高度,版本.有alpha,
        )

    def _派生(自身,源:图片,目标:图像请求目标)->图片:
        '先按偏好字节编码。仍超硬上限就缩小长边再编'
        引用尺寸=(源.宽度,源.高度)
        if 目标.宽度>=源.宽度 and 目标.高度>=源.高度 and len(源.数据)<=目标.目标字节:
            return 源
        长边=目标.宽度 if 源.宽度>=源.高度 else 目标.高度
        尺寸=请求投影工具.长边尺寸(源.宽度,源.高度,长边)
        if 尺寸.宽度>目标.宽度 or 尺寸.高度>目标.高度:
            尺寸=请求投影工具.请求图像尺寸(源.宽度,源.高度,源.宽度*源.高度,目标.宽度,目标.高度)
        while True:
            候选=源.编码进(目标.目标字节,尺寸)
            if len(候选.数据)<=目标.最大字节:
                return 候选
            当前长边=max(候选.宽度,候选.高度)
            if 当前长边==1:
                raise 附件错误(
                    f'图像在 1x1 像素时仍超过 {目标.最大字节} 字节的请求上限，请提高图像字节上限'
                )
            因子=max(自身.缩放策略.最小缩小因子,math.sqrt(len(候选.数据)/(自身.缩放策略.字节余量*目标.最大字节)))
            下一长边=max(1,min(当前长边-1,int(当前长边/因子)))
            尺寸=请求投影工具.长边尺寸(引用尺寸[0],引用尺寸[1],下一长边)

    def _读缓存(自身,路径:str,目标:图像请求目标,期望alpha:bool)->图片|None:
        '缓存必须仍是 8 位 sRGB，并且不大于目标'
        try:
            文件=open(路径,'rb')
            try:
                数据=文件.read()
            finally:
                文件.close()
        except FileNotFoundError:
            return None
        except OSError as 错误:
            raise 附件错误('无法读取请求图像缓存') from 错误
        if len(数据)>目标.最大字节:
            return None
        图片结果=图片.探测(数据)
        if (图片结果.深度!='uchar' or 图片结果.色彩空间!='srgb'
                or 图片结果.宽度>目标.宽度 or 图片结果.高度>目标.高度
                or not 图片结果.alpha兼容(期望alpha)):
            return None
        return 图片结果

    def _写缓存(自身,路径:str,数据:bytes):
        '先写临时文件，再原子替换到缓存路径'
        原子发布工具.发布(路径,数据,耐久档_完整)
