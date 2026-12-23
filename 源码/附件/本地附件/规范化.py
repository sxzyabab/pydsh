'确定性的、与存储后端无关的图像规范化'
from __future__ import annotations
from io import BytesIO
from typing import TYPE_CHECKING as 仅类型检查
from PIL import ImageOps
from ..附件 import 附件错误,图像准入错误
from ..附件 import 请求图像尺寸
from ..附件 import 投影尺寸
from .编码 import 耗尽编码,栅格字节,编码首个不超限,编码阶梯
from .图像 import 检测图像,编码alpha是否兼容
from .锐化 import 获取锐化
if 仅类型检查:
    from ..附件 import 规范化策略
    from .图像 import 已检测图像
__all__=['能否直通规范化','规范化图像']

def 能否直通规范化(检测结果:已检测图像,字节数:int,策略:规范化策略)->bool:
    '已经是单帧 8 位 sRGB，并且没超过策略时，字节可以原样留下'
    return (检测结果.媒体类型!='image/gif'
        and not 检测结果.是否动画
        and not 检测结果.携带元数据
        and 检测结果.深度=='uchar'
        and 检测结果.色彩空间=='srgb'
        and 字节数<=策略.最大字节
        and 检测结果.宽度*检测结果.高度<=策略.最大像素
        and max(检测结果.宽度,检测结果.高度)<=策略.最大边长)

def _验证规范化图像(图像:栅格字节,期望alpha:bool|None)->栅格字节:
    '再检测一遍，确认输出是单帧 8 位 sRGB，并且尺寸和类型没变'
    检测结果=检测图像(图像.数据)
    if (检测结果.媒体类型!=图像.媒体类型
        or 检测结果.宽度!=图像.宽度
        or 检测结果.高度!=图像.高度
        or 检测结果.是否动画
        or 检测结果.携带元数据
        or 检测结果.深度!='uchar'
        or 检测结果.色彩空间!='srgb'
        or not 编码alpha是否兼容(期望alpha,检测结果)):
        raise 附件错误('图像规范化没有产出元数据自洽的单帧 8 位 sRGB 图像（这是编码器缺陷）')
    return 图像

def _初始尺寸(检测结果:已检测图像,策略:规范化策略)->投影尺寸:
    '先按总像素预算缩小，长边仍超限时再按长边缩，不放大'
    预算=请求图像尺寸(检测结果.宽度,检测结果.高度,策略.最大像素)
    长边=max(预算.宽度,预算.高度)
    if 长边<=策略.最大边长:
        return 预算
    缩放=策略.最大边长/长边
    return 投影尺寸(max(1,int(预算.宽度*缩放)),max(1,int(预算.高度*缩放)))

def _准备管线(数据:bytes,宽:int,高:int)->object:
    '定向、去掉元数据，并缩进给定尺寸。图已经更小则不再放大'
    with 获取锐化().open(BytesIO(数据)) as 源:
        定向=ImageOps.exif_transpose(源)
        if 定向.mode not in ('RGB','RGBA'):
            定向=定向.convert('RGBA' if 'A' in 定向.mode else 'RGB')
        定向.thumbnail((宽,高),获取锐化().Resampling.LANCZOS)
        return 定向

def 规范化图像(数据:bytes,检测结果:已检测图像,策略:规范化策略)->栅格字节:
    '得到可以落盘的字节。GIF 不约束 alpha，其余格式按源事实核对'
    if 能否直通规范化(检测结果,len(数据),策略):
        return 栅格字节(数据,检测结果.媒体类型,检测结果.宽度,检测结果.高度)
    try:
        尺寸=_初始尺寸(检测结果,策略)
        准备结果=_准备管线(数据,尺寸.宽度,尺寸.高度)
        编码结果=编码首个不超限(编码阶梯(准备结果,检测结果.有alpha),策略.最大字节)
        选中=编码结果.最小 if isinstance(编码结果,耗尽编码) else 编码结果
        期望alpha=None if 检测结果.媒体类型=='image/gif' else 检测结果.有alpha
        return _验证规范化图像(选中,期望alpha)
    except 附件错误:
        raise
    except (OSError,ValueError,SyntaxError) as 错误:
        if 检测结果.媒体类型=='image/png' and 检测结果.深度!='uchar':
            源描述=f"{('16-bit' if 检测结果.深度=='ushort' else 检测结果.深度)} PNG"
        else:
            源描述=f"{检测结果.深度} {检测结果.媒体类型.split('/',1)[1].upper()}"
        raise 图像准入错误(f'{源描述} 无法转换成规范化的 8-bit sRGB 形式，请转成 8-bit PNG/JPEG/WebP 后重试') from 错误
