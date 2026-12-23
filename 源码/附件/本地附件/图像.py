'栅格检查。准入时全解码，已核对的读取只探头'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from io import BytesIO
from PIL import ImageOps
from ..附件 import 图像准入错误
from .锐化 import 获取锐化
__all__=['已检测图像','编码alpha是否兼容','探测图像','检测图像']

@数据类(frozen=True)
class 已检测图像:
    '打开栅格后得到的内在事实'
    媒体类型:str
    宽度:int
    高度:int
    是否动画:bool
    携带元数据:bool
    深度:str
    色彩空间:str
    有alpha:bool

媒体类型表={
    'PNG':'image/png',
    'JPEG':'image/jpeg',
    'WEBP':'image/webp',
    'GIF':'image/gif',
}

def _携带保留元数据(图像:object)->bool:
    '字节里是否还留着描述、色彩配置或方向'
    信息=图像.info or {}
    return any(键 in 信息 for 键 in ('exif','xmp','icc_profile','photoshop','comment')) or getattr(图像,'text',None) is not None

def _样本深度(模式:str)->str:
    '16 位整型记为 ushort，其余记为 uchar'
    if 模式 in ('I;16','I;16B','I;16L'):
        return 'ushort'
    return 'uchar'

def _色彩空间(模式:str)->str:
    '常见 sRGB 族记为 srgb，其余保留模式名'
    if 模式 in ('RGB','RGBA','L','LA','P'):
        return 'srgb'
    return 模式.lower()

def _图像元数据(图像:object)->已检测图像:
    '从已经打开的图像取出方向校正后的宽高和格式事实'
    格式=图像.format
    if 格式 not in 媒体类型表:
        raise 图像准入错误('图像数据不受支持或已损坏')
    定向后=ImageOps.exif_transpose(图像)
    宽,高=定向后.size
    帧数=getattr(图像,'n_frames',1)
    有alpha='A' in 定向后.mode or (定向后.mode=='P' and 'transparency' in 定向后.info)
    return 已检测图像(
        媒体类型表[格式],宽,高,帧数>1,_携带保留元数据(图像),
        _样本深度(定向后.mode),_色彩空间(定向后.mode),有alpha,
    )

def 编码alpha是否兼容(源有alpha:bool|None,输出:已检测图像)->bool:
    '全不透明的 WebP 可以不带 alpha 平面，其余必须和源一致'
    if 源有alpha is None:
        return True
    if 输出.有alpha==源有alpha:
        return True
    return 源有alpha and (not 输出.有alpha) and 输出.媒体类型=='image/webp'

def 探测图像(数据:bytes)->已检测图像:
    '只读栅格头，不解码像素'
    try:
        with 获取锐化().open(BytesIO(数据)) as 图像:
            return _图像元数据(图像)
    except 图像准入错误:
        raise
    except (OSError,ValueError,SyntaxError) as 错误:
        raise 图像准入错误('图像数据不受支持或已损坏') from 错误

def 检测图像(数据:bytes,最大像素:int|None=None,最大边长:int|None=None)->已检测图像:
    '全解码栅格。给出上限时，像素或单边超出就拒绝'
    try:
        with 获取锐化().open(BytesIO(数据)) as 图像:
            图像.load()
            结果=_图像元数据(图像)
    except 图像准入错误:
        raise
    except (OSError,ValueError,SyntaxError) as 错误:
        raise 图像准入错误('图像数据不受支持或已损坏') from 错误
    if 最大像素 is not None and 结果.宽度*结果.高度>最大像素:
        raise 图像准入错误(f'图像解码后的像素总数 {结果.宽度*结果.高度} 超过上限 {最大像素}')
    if 最大边长 is not None and max(结果.宽度,结果.高度)>最大边长:
        raise 图像准入错误(f'图像单边像素 {max(结果.宽度,结果.高度)} 超过上限 {最大边长}')
    return 结果
