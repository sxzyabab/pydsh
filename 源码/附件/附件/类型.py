'耐久附件词汇。线路键只出现在从原始与转字典'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 附件错误

__all__=[
    '图像媒体类型','投影尺寸','图像附件限额','规范化策略',
    '保存图像附件','保存文件附件','保存文件流附件','图像附件引用','文件附件引用','已存储图像',
    '图像请求目标','请求图像附件',
]

图像媒体类型=('image/png','image/jpeg','image/webp','image/gif')


@数据类(frozen=True)
class 投影尺寸:
    '向内取整后的宽和高。小图不会被放大'
    宽度:int
    高度:int


@数据类(frozen=True)
class 图像附件限额:
    '部署解析后的图像上限'
    单图最大字节:int
    每消息最大张数:int
    每消息最大字节:int
    最大像素:int
    最大边长:int
    媒体类型:tuple

    def 转字典(自身)->dict:
        '线路字段沿用 ImageAttachmentLimits'
        return {
            'maxImageBytes':自身.单图最大字节,
            'maxImagesPerMessage':自身.每消息最大张数,
            'maxMessageImageBytes':自身.每消息最大字节,
            'maxImagePixels':自身.最大像素,
            'maxImageDimension':自身.最大边长,
            'mediaTypes':自身.媒体类型,
        }


@数据类(frozen=True)
class 规范化策略:
    '落盘前的像素、长边和字节目标'
    最大像素:int
    最大边长:int
    最大字节:int


@数据类(frozen=True)
class 保存图像附件:
    '待验证的一张图。名称只作显示，不当成路径'
    数据:bytes
    媒体类型:str
    名称:str=None


@数据类(frozen=True)
class 保存文件附件:
    '按原字节提交的一份文件。名称只作显示'
    数据:bytes
    名称:str=None


@数据类(frozen=True)
class 保存文件流附件:
    '按有界块提交的一份文件。名称只作显示'
    数据:object
    名称:str=None


@数据类(frozen=True)
class 图像附件引用:
    '内容寻址的规范化图像。标识不是路径，也不是凭据'
    附件标识:str
    媒体类型:str
    字节数:int
    宽度:int
    高度:int
    名称:str=None
    原始宽:int=None
    原始高:int=None

    @classmethod
    def 从原始(类,数据:object)->图像附件引用:
        '从会话日志或线路字典读出引用'
        if type(数据) is not dict:
            raise 附件错误('图像附件引用必须是对象')
        if 'attachmentId' not in 数据 or 'mediaType' not in 数据 or 'bytes' not in 数据:
            raise 附件错误('图像附件引用缺少标识、类型或字节数')
        if 'width' not in 数据 or 'height' not in 数据:
            raise 附件错误('图像附件引用缺少宽或高')
        名称=数据['name'] if 'name' in 数据 else None
        原始宽=None
        原始高=None
        if 'originalDimensions' in 数据 and 数据['originalDimensions'] is not None:
            尺寸=数据['originalDimensions']
            if type(尺寸) is not dict or 'width' not in 尺寸 or 'height' not in 尺寸:
                raise 附件错误('图像附件引用的原始尺寸不完整')
            原始宽=尺寸['width']
            原始高=尺寸['height']
        return 类(
            数据['attachmentId'],数据['mediaType'],数据['bytes'],
            数据['width'],数据['height'],名称,原始宽,原始高,
        )

    def 转字典(自身)->dict:
        '交给会话日志或线路前按线上字段组回'
        结果={
            'attachmentId':自身.附件标识,
            'mediaType':自身.媒体类型,
            'bytes':自身.字节数,
            'width':自身.宽度,
            'height':自身.高度,
        }
        if 自身.名称 is not None:
            结果['name']=自身.名称
        if 自身.原始宽 is not None and 自身.原始高 is not None:
            结果['originalDimensions']={'width':自身.原始宽,'height':自身.原始高}
        return 结果


@数据类(frozen=True)
class 文件附件引用:
    '按原字节保存的文件引用'
    附件标识:str
    名称:str
    字节数:int

    @classmethod
    def 从原始(类,数据:object)->文件附件引用:
        '从会话日志或线路字典读出文件引用'
        if type(数据) is not dict:
            raise 附件错误('文件附件引用必须是对象')
        if 'attachmentId' not in 数据 or 'name' not in 数据 or 'bytes' not in 数据:
            raise 附件错误('文件附件引用缺少标识、名称或字节数')
        return 类(数据['attachmentId'],数据['name'],数据['bytes'])

    def 转字典(自身)->dict:
        '交给会话日志或线路前按线上字段组回'
        return {
            'attachmentId':自身.附件标识,
            'name':自身.名称,
            'bytes':自身.字节数,
        }


@数据类(frozen=True)
class 已存储图像:
    '读回并核对过的图像'
    引用:图像附件引用
    数据:bytes


@数据类(frozen=True)
class 图像请求目标:
    '一条路由选定的请求尺寸和字节目标。目标大于源时保留源尺寸'
    宽度:int
    高度:int
    最大字节:int
    目标字节:int


@数据类(frozen=True)
class 请求图像附件:
    '从规范化图像导出的请求版本。深度和色彩空间固定为 8 位 sRGB'
    变体标识:str
    附件:图像附件引用
    数据:bytes
    媒体类型:str
    字节数:int
    宽度:int
    高度:int
    有alpha:bool
    深度:str='uchar'
    色彩空间:str='srgb'
