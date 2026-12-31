'图像结果的读取。只认耐久图像，信封不完整就整张卡不要'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from .工具块 import 工具块读取

__all__=['图像附件','图像材料','图像解析']

图像信封=re.compile(r'^<path>[^\n]*</path>\n<type>image</type>\n<content>\n[\s\S]*\n</content>$')
图像媒体类型=frozenset(['image/png','image/jpeg','image/webp','image/gif'])
读取图像工具名='read_image'


@数据类(frozen=True)
class 图像附件:
    '一张耐久图像。名称与原始尺寸只在有值时出现'
    标识:str
    媒体类型:str
    字节:int
    宽度:int
    高度:int
    名称:str|None=None
    原始宽:int|None=None
    原始高:int|None=None

    def 计算份额(自身)->dict:
        '交给附件呈现方的一条引用。键名是附件协议原文'
        附件={
            'attachmentId':自身.标识,
            'mediaType':自身.媒体类型,
            'bytes':自身.字节,
            'width':自身.宽度,
            'height':自身.高度,
        }
        if 自身.名称 is not None:
            附件['name']=自身.名称
        if 自身.原始宽 is not None:
            附件['originalDimensions']={'width':自身.原始宽,'height':自身.原始高}
        return 附件

    def 尺寸文字(自身)->str:
        '尺寸与字节。归一化时缩小过就一并说明'
        if 自身.原始宽 is None:
            return f'{自身.宽度}x{自身.高度}px，{自身.字节} 字节'
        return (f'{自身.宽度}x{自身.高度}px'
            f'（由 {自身.原始宽}x{自身.原始高}px 缩小），'
            f'{自身.字节} 字节')


@数据类(frozen=True)
class 图像材料:
    '一轮图像结果的只读材料。额外文是信封以外的文本块'
    路径:str
    附件列:tuple
    额外文:str|None


class 图像解析:
    '读图调用与结果的读法'

    @staticmethod
    def 是图像媒体类型(值:object)->bool:
        '四种耐久图像媒体类型'
        return 值 in 图像媒体类型

    @staticmethod
    def 是正整数(值:object)->bool:
        '大于 0 的整数'
        return type(值) is int and 值>0

    @staticmethod
    def 读元路径(元数据:object)->str|None:
        '只要非空 path。嵌套调用可以没有元数据'
        if type(元数据) is not dict:
            return None
        路径=元数据.get('path')
        if type(路径) is not str or 路径=='':
            return None
        return 路径

    @classmethod
    def 读附件(类,附件:object)->图像附件|None:
        '一个图像块里的附件。任一字段畸形就给 None'
        if type(附件) is not dict:
            return None
        标识=附件.get('attachmentId')
        媒体=附件.get('mediaType')
        if type(标识) is not str or 标识=='':
            return None
        if not 类.是图像媒体类型(媒体):
            return None
        if not 类.是正整数(附件.get('bytes')):
            return None
        if not 类.是正整数(附件.get('width')) or not 类.是正整数(附件.get('height')):
            return None
        名称=附件.get('name')
        if 名称 is not None and type(名称) is not str:
            return None
        #原始尺寸成对才收下，缺这一项就当没有缩过
        原始宽=None
        原始高=None
        if 'originalDimensions' in 附件:
            原始=附件['originalDimensions']
            if type(原始) is not dict:
                return None
            if not 类.是正整数(原始.get('width')) or not 类.是正整数(原始.get('height')):
                return None
            原始宽=原始['width']
            原始高=原始['height']
        return 图像附件(
            标识=标识,
            媒体类型=媒体,
            字节=附件['bytes'],
            宽度=附件['width'],
            高度=附件['height'],
            名称=名称,
            原始宽=原始宽,
            原始高=原始高,
        )

    @classmethod
    def 读附件列(类,内容:list)->tuple|None:
        '按结果顺序收图像块。任一畸形图像块则整卡放弃'
        附件列=[]
        for 部分 in 内容:
            if type(部分) is not dict or 部分.get('type')!='image':
                continue
            附件=类.读附件(部分.get('attachment'))
            if 附件 is None:
                return None
            附件列.append(附件)
        return tuple(附件列) if len(附件列)>0 else None

    @staticmethod
    def 读额外文(内容:list)->str|None:
        '信封以外的文本块按顺序接上'
        段=[]
        for 部分 in 内容:
            if type(部分) is not dict or 部分.get('type')!='text':
                continue
            文本=部分.get('text')
            if type(文本) is str and 图像信封.search(文本) is None:
                段.append(文本)
        return None if len(段)==0 else '\n'.join(段)

    @staticmethod
    def 全部可画(内容:list)->bool:
        '每一块都是带文本的 text 或 image'
        for 部分 in 内容:
            if type(部分) is not dict:
                return False
            类型=部分.get('type')
            if 类型=='image':
                continue
            if 类型=='text' and type(部分.get('text')) is str:
                continue
            return False
        return True

    @staticmethod
    def 有信封(内容:list)->bool:
        '内容里至少一块是读图信封'
        for 部分 in 内容:
            if type(部分) is not dict or 部分.get('type')!='text':
                continue
            文本=部分.get('text')
            if type(文本) is str and 图像信封.search(文本) is not None:
                return True
        return False

    @classmethod
    def 解析图像材料(类,块:dict)->图像材料|None:
        '已结算读图的图像材料。运行中、失败或信封不完整时给 None'
        if 'kind' not in 块 or 块.get('isError'):
            return None
        已解析=工具块读取.解析调用(块)
        if 已解析 is None or 已解析.名称!=读取图像工具名:
            return None
        文件路径=已解析.参数.get('file_path')
        if type(文件路径) is not str or 文件路径.strip()=='':
            return None
        #根调用要元数据给路径；嵌套调用没元数据时退回参数里的 file_path
        元路径=类.读元路径(块.get('meta'))
        if 元路径 is not None:
            路径=元路径
        elif 块.get('parentCallId') is not None:
            路径=文件路径
        else:
            return None
        内容=块['content']
        if not 类.全部可画(内容) or not 类.有信封(内容):
            return None
        附件列=类.读附件列(内容)
        if 附件列 is None:
            return None
        return 图像材料(路径=路径,附件列=附件列,额外文=类.读额外文(内容))
