'一份栅格字节与它自己检出的事实：探测、规范化、按阶梯编码'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from io import BytesIO
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from PIL import Image,ImageOps#只在探测与规范化时用
lazy from ..附件 import 附件错误,图像准入错误
lazy from ..附件 import 请求投影工具,投影尺寸
if 仅类型检查:
    from ..附件 import 规范化策略
__all__=['图片']

图像编码质量阶梯=(85,75,60)#JPEG 与 WebP 共用阶梯
WEBP编码力度=0#固定 WebP 力度
媒体类型表={'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp','GIF':'image/gif'}


@数据类(frozen=True)
class 图片:
    '一份栅格字节与它自己检出的事实。构造只走 探测 与 检测'
    数据:bytes
    媒体类型:str
    宽度:int
    高度:int
    是否动画:bool
    携带元数据:bool
    深度:str
    色彩空间:str
    有alpha:bool

    ################################ 构造 ################################

    @classmethod
    def 探测(类,数据:bytes)->图片:
        '只读栅格头，不解码像素'
        try:
            with Image.open(BytesIO(数据)) as 图像:
                return 类._从已打开(数据,图像)
        except 图像准入错误:
            raise
        except (OSError,ValueError,SyntaxError) as 错误:
            raise 图像准入错误('图像数据不受支持或已损坏') from 错误

    @classmethod
    def 检测(类,数据:bytes,最大像素:int|None=None,最大边长:int|None=None)->图片:
        '全解码栅格。给出上限时，像素或单边超出就拒绝'
        try:
            with Image.open(BytesIO(数据)) as 图像:
                图像.load()
                结果=类._从已打开(数据,图像)
        except 图像准入错误:
            raise
        except (OSError,ValueError,SyntaxError) as 错误:
            raise 图像准入错误('图像数据不受支持或已损坏') from 错误
        if 最大像素 is not None and 结果.宽度*结果.高度>最大像素:
            raise 图像准入错误(f'图像解码后的像素总数 {结果.宽度*结果.高度} 超过上限 {最大像素}')
        if 最大边长 is not None and max(结果.宽度,结果.高度)>最大边长:
            raise 图像准入错误(f'图像单边像素 {max(结果.宽度,结果.高度)} 超过上限 {最大边长}')
        return 结果

    @classmethod
    def _从已打开(类,数据:bytes,图像:object)->图片:
        '从已经打开的图像取出方向校正后的宽高与格式事实'
        格式=图像.format
        if 格式 not in 媒体类型表:
            raise 图像准入错误('图像数据不受支持或已损坏')
        定向后=ImageOps.exif_transpose(图像)
        宽,高=定向后.size
        帧数=getattr(图像,'n_frames',1)
        有alpha='A' in 定向后.mode or (定向后.mode=='P' and 'transparency' in 定向后.info)
        信息=图像.info or {}
        携带元数据=any(键 in 信息 for 键 in ('exif','xmp','icc_profile','photoshop','comment')) or getattr(图像,'text',None) is not None
        模式=定向后.mode
        深度='ushort' if 模式 in ('I;16','I;16B','I;16L') else 'uchar'
        色彩空间='srgb' if 模式 in ('RGB','RGBA','L','LA','P') else 模式.lower()
        return 类(数据,媒体类型表[格式],宽,高,帧数>1,携带元数据,深度,色彩空间,有alpha)

    ################################ 判断 ################################

    def alpha兼容(自身,源有alpha:bool|None)->bool:
        '全不透明的 WebP 可以不带 alpha 平面，其余必须和源一致'
        if 源有alpha is None:
            return True
        if 自身.有alpha==源有alpha:
            return True
        return 源有alpha and (not 自身.有alpha) and 自身.媒体类型=='image/webp'

    ################################ 规范化 ################################

    def 规范化(自身,策略:规范化策略)->图片:
        '得到可以落盘的图片。GIF 不约束 alpha，其余格式按源事实核对'
        if (自身.媒体类型!='image/gif' and not 自身.是否动画 and not 自身.携带元数据
            and 自身.深度=='uchar' and 自身.色彩空间=='srgb'
            and len(自身.数据)<=策略.最大字节
            and 自身.宽度*自身.高度<=策略.最大像素
            and max(自身.宽度,自身.高度)<=策略.最大边长):
            return 自身
        try:
            尺寸=自身._初始尺寸(策略)
            字节=自身._选一档(自身._准备管线(尺寸),策略.最大字节)
            结果=图片.检测(字节)
            结果._断言规范化(None if 自身.媒体类型=='image/gif' else 自身.有alpha)
            return 结果
        except 附件错误:
            raise
        except (OSError,ValueError,SyntaxError) as 错误:
            if 自身.媒体类型=='image/png' and 自身.深度!='uchar':
                源描述=f"{('16-bit' if 自身.深度=='ushort' else 自身.深度)} PNG"
            else:
                源描述=f"{自身.深度} {自身.媒体类型.split('/',1)[1].upper()}"
            raise 图像准入错误(f'{源描述} 无法转换成规范化的 8-bit sRGB 形式，请转成 8-bit PNG/JPEG/WebP 后重试') from 错误

    def _断言规范化(自身,期望alpha:bool|None):
        '输出必须是单帧 8 位 sRGB，且 alpha 与源事实兼容'
        if (自身.是否动画 or 自身.携带元数据 or 自身.深度!='uchar'
            or 自身.色彩空间!='srgb' or not 自身.alpha兼容(期望alpha)):
            raise 附件错误('图像规范化没有产出元数据自洽的单帧 8 位 sRGB 图像（这是编码器缺陷）')

    def _初始尺寸(自身,策略:规范化策略)->投影尺寸:
        '先按总像素预算缩小，长边仍超限时再按长边缩，不放大'
        预算=请求投影工具.请求图像尺寸(自身.宽度,自身.高度,策略.最大像素)
        长边=max(预算.宽度,预算.高度)
        if 长边<=策略.最大边长:
            return 预算
        缩放=策略.最大边长/长边
        return 投影尺寸(max(1,int(预算.宽度*缩放)),max(1,int(预算.高度*缩放)))

    def _准备管线(自身,尺寸:投影尺寸)->object:
        '定向、去掉元数据，并缩进给定尺寸。图已经更小则不再放大'
        with Image.open(BytesIO(自身.数据)) as 源:
            定向=ImageOps.exif_transpose(源)
            if 定向.mode not in ('RGB','RGBA'):
                定向=定向.convert('RGBA' if 'A' in 定向.mode else 'RGB')
            定向.thumbnail((尺寸.宽度,尺寸.高度),Image.Resampling.LANCZOS)
            return 定向

    ################################ 编码 ################################

    def 编码进(自身,最大字节:int,尺寸:投影尺寸|None=None)->图片:
        '按质量阶梯编码，首个不超限即停。给了尺寸就先缩，不放大。产物核对 alpha 与源一致'
        图像=自身._打开成srgb()
        if 尺寸 is not None:
            图像.thumbnail((尺寸.宽度,尺寸.高度),Image.Resampling.LANCZOS)
        结果=图片.检测(自身._选一档(图像,最大字节))
        结果._断言规范化(自身.有alpha)
        return 结果

    def _打开成srgb(自身)->object:
        '打开成 sRGB 图像，不改尺寸'
        图像=Image.open(BytesIO(自身.数据))
        if 图像.mode not in ('RGB','RGBA'):
            图像=图像.convert('RGBA' if 'A' in 图像.mode else 'RGB')
        return 图像

    def _选一档(自身,图像:object,最大字节:int)->bytes:
        '按质量阶梯试编码。第一档不超限就停，否则留下字节最少的一档'
        候选表=图片._候选(图像,自身.有alpha)
        最小=候选表[0].运行()
        if len(最小)<=最大字节:
            return 最小
        for 候选 in 候选表[1:]:
            字节=候选.运行()
            if len(字节)<=最大字节:
                return 字节
            if len(字节)<len(最小):
                最小=字节
        return 最小

    @staticmethod
    def _候选(图像:object,有alpha:bool)->list:
        '有 alpha 用 WebP，否则用 JPEG。质量从高到低'
        媒体类型='image/webp' if 有alpha else 'image/jpeg'
        return [_候选编码(图像,媒体类型,质量) for 质量 in 图像编码质量阶梯]


class _候选编码:
    '惰性质量阶梯上的一档。图像在构造时复制，避免各档互相改到'
    def __init__(自身,图像:object,媒体类型:str,质量:int):
        '质量是这一档的编码质量'
        自身.图像=图像.copy()
        自身.媒体类型=媒体类型
        自身.质量=质量

    def 运行(自身)->bytes:
        '按这一档的质量编码'
        缓冲=BytesIO()
        if 自身.媒体类型=='image/webp':
            自身.图像.save(缓冲,format='WEBP',quality=自身.质量,method=WEBP编码力度)
        else:
            自身.图像.save(缓冲,format='JPEG',quality=自身.质量)
        return 缓冲.getvalue()
