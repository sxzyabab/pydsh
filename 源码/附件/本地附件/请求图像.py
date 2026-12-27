'模型请求用的确定性缓存图像'
from __future__ import annotations
import math,os,uuid
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码,摘要十六进制
from io import BytesIO
from ..附件 import 图像变体标识
from ..附件 import 附件错误
from ..附件 import 请求图像附件,请求图像尺寸,长边尺寸
from .编码 import WEBP编码力度,图像编码质量阶梯,耗尽编码,栅格字节,编码首个不超限,编码阶梯
from .图像 import 探测图像,检测图像,编码alpha是否兼容
from .锐化 import 获取锐化
if 仅类型检查:
    from ..附件 import 图像附件引用,图像请求目标,已存储图像,请求图像附件,投影尺寸
__all__=['请求图像变换版本','请求图像缩放策略','请求图像变体标识','读取请求图像文件']

请求图像变换版本='request-image-v7'

@数据类(frozen=True)
class 请求图像缩放策略:
    '超限后缩小长边的控制'
    最小缩小因子:float
    字节余量:float

def _检查正整数(值:object,名称:str):
    '宽、高和字节预算都必须是正整数。布尔不算'
    if isinstance(值,bool) or not isinstance(值,int) or 值<=0:
        raise 附件错误(名称+' 必须是正整数')

def _验证目标(目标:图像请求目标):
    '宽高、硬上限和偏好字节都要是正整数，偏好不得超过硬上限'
    _检查正整数(目标.宽度,'图像请求宽度')
    _检查正整数(目标.高度,'图像请求高度')
    _检查正整数(目标.最大字节,'图像请求 maxImageBytes')
    _检查正整数(目标.目标字节,'图像请求 imageTargetBytes')
    if 目标.目标字节>目标.最大字节:
        raise 附件错误('图像请求 imageTargetBytes 不能超过 maxImageBytes')

def _描述符(附件引用:图像附件引用,目标:图像请求目标,策略:请求图像缩放策略)->str:
    '变体身份覆盖的字段。键序参与哈希，不能换'
    return 紧凑json编码({
        'transformVersion':请求图像变换版本,
        'attachmentId':附件引用.附件标识,
        'targetWidth':目标.宽度,
        'targetHeight':目标.高度,
        'maxImageBytes':目标.最大字节,
        'imageTargetBytes':目标.目标字节,
        'resize':{'minShrinkFactor':策略.最小缩小因子,'byteHeadroom':策略.字节余量},
        'encoding':{
            'webpQualities':list(图像编码质量阶梯),
            'webpEffort':WEBP编码力度,
            'jpegQualities':list(图像编码质量阶梯),
            'order':['alpha:webp','opaque:jpeg'],
            'colourspace':'srgb',
        },
    })

def 请求图像变体标识(附件引用:图像附件引用,目标:图像请求目标,策略:请求图像缩放策略)->object:
    '由附件标识、目标和缩放策略算出的身份'
    return 图像变体标识('sha256:'+摘要十六进制(_描述符(附件引用,目标,策略)))

def _源管线(已存储:已存储图像)->object:
    '把已验证字节打开成 sRGB 图像'
    图像=获取锐化().open(BytesIO(已存储.数据))
    if 图像.mode not in ('RGB','RGBA'):
        图像=图像.convert('RGBA' if 'A' in 图像.mode else 'RGB')
    return 图像

def _管线(已存储:已存储图像,尺寸:投影尺寸)->object:
    '只缩到给定尺寸，不放大'
    图像=_源管线(已存储)
    重采样=获取锐化().Resampling.LANCZOS
    图像.thumbnail((尺寸.宽度,尺寸.高度),重采样)
    return 图像

def _创建请求图像(已存储:已存储图像,目标:图像请求目标,有alpha:bool,策略:请求图像缩放策略)->栅格字节:
    '先按偏好字节编码。仍超硬上限就缩小长边再编'
    引用=已存储.引用
    if 目标.宽度>=引用.宽度 and 目标.高度>=引用.高度 and len(已存储.数据)<=目标.目标字节:
        return 栅格字节(已存储.数据,引用.媒体类型,引用.宽度,引用.高度,有alpha)
    长边=目标.宽度 if 引用.宽度>=引用.高度 else 目标.高度
    尺寸=长边尺寸(引用.宽度,引用.高度,长边)
    if 尺寸.宽度>目标.宽度 or 尺寸.高度>目标.高度:
        尺寸=请求图像尺寸(引用.宽度,引用.高度,引用.宽度*引用.高度,目标.宽度,目标.高度)
    while True:
        编码结果=编码首个不超限(编码阶梯(_管线(已存储,尺寸),有alpha),目标.目标字节)
        候选=编码结果.最小 if isinstance(编码结果,耗尽编码) else 编码结果
        if len(候选.数据)<=目标.最大字节:
            return 候选
        当前长边=max(候选.宽度,候选.高度)
        if 当前长边==1:
            raise 附件错误(
                f'图像在 1x1 像素时仍超过 {目标.最大字节} 字节的请求上限，请提高图像字节上限'
            )
        因子=max(策略.最小缩小因子,math.sqrt(len(候选.数据)/(策略.字节余量*目标.最大字节)))
        下一长边=max(1,min(当前长边-1,int(当前长边/因子)))
        尺寸=长边尺寸(引用.宽度,引用.高度,下一长边)

def _缓存路径(根:str,摘要:str)->str:
    '请求图像按摘要前两位分桶'
    return os.path.join(根,'request-images',摘要[:2],摘要)

def _读取缓存(路径:str,目标:图像请求目标,期望alpha:bool)->栅格字节|None:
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
    检测结果=探测图像(数据)
    if (检测结果.深度!='uchar' or 检测结果.色彩空间!='srgb'
            or 检测结果.宽度>目标.宽度 or 检测结果.高度>目标.高度
            or not 编码alpha是否兼容(期望alpha,检测结果)):
        return None
    return 栅格字节(数据,检测结果.媒体类型,检测结果.宽度,检测结果.高度,检测结果.有alpha)

def _验证请求图像(图像:栅格字节,期望alpha:bool)->栅格字节:
    '重编码的结果必须和检测出的 8 位 sRGB 事实一致'
    检测结果=检测图像(图像.数据)
    if (检测结果.深度!='uchar' or 检测结果.色彩空间!='srgb'
            or 检测结果.宽度!=图像.宽度 or 检测结果.高度!=图像.高度
            or 检测结果.媒体类型!=图像.媒体类型
            or not 编码alpha是否兼容(期望alpha,检测结果)):
        raise 附件错误('编码出的模型请求图像与它已核实的 8 位 sRGB 元数据不符（这是编码器缺陷）')
    return 栅格字节(图像.数据,图像.媒体类型,图像.宽度,图像.高度,检测结果.有alpha)

def _写入缓存(路径:str,数据:bytes):
    '先写临时文件，再原子替换到缓存路径'
    os.makedirs(os.path.dirname(路径),exist_ok=True)
    临时=路径+'.'+str(uuid.uuid4())+'.tmp'
    try:
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY|(os.O_BINARY if os.name=='nt' else 0)
        描述符=os.open(临时,标志)
        try:
            已写字节=0
            while 已写字节<len(数据):
                已写字节+=os.write(描述符,数据[已写字节:])
        finally:
            os.close(描述符)
        os.replace(临时,路径)
    finally:
        try:
            os.unlink(临时)
        except FileNotFoundError:
            pass

def 读取请求图像文件(根:str,已存储:已存储图像,目标:图像请求目标,策略:请求图像缩放策略)->请求图像附件:
    '缓存命中就用缓存。原字节能直接当请求版本时不写缓存'
    _验证目标(目标)
    源=探测图像(已存储.数据)
    变体标识=请求图像变体标识(已存储.引用,目标,策略)
    摘要=str(变体标识)[len('sha256:'):]
    路径=_缓存路径(根,摘要)
    缓存=_读取缓存(路径,目标,源.有alpha)
    新建=_创建请求图像(已存储,目标,源.有alpha,策略) if 缓存 is None else None
    if 缓存 is not None:
        版本=缓存
    elif 新建.数据 is 已存储.数据:
        版本=栅格字节(新建.数据,新建.媒体类型,新建.宽度,新建.高度,源.有alpha)
    else:
        版本=_验证请求图像(新建,源.有alpha)
    if 缓存 is None and 版本.数据 is not 已存储.数据:
        _写入缓存(路径,版本.数据)
    return 请求图像附件(变体标识,已存储.引用,版本.数据,版本.媒体类型,len(版本.数据),版本.宽度,版本.高度,版本.有alpha)
