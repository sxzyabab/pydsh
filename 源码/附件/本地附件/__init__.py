'本地磁盘附件存储后端'
from __future__ import annotations
lazy import threading
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from ..附件 import 附件插件,图像媒体类型,图像附件限额,规范化策略,图像附件引用,文件附件引用
lazy from . import 附件库,图像,请求图像,并发
lazy from .附件库 import 本地附件库
lazy from .请求图像 import 请求图像缓存,请求图像缩放策略
lazy from .并发 import 压缩限流器,共享请求
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..附件 import (
        保存图像附件,保存文件附件,保存文件流附件,
        已存储图像,图像请求目标,请求图像附件,
    )
__all__=[
    '本地附件配置',
    '本地附件插件','引用工具',
]

class 引用工具:
    '把线上字典或已构造的引用收成附件引用对象'

    @staticmethod
    def 收引用(引用:object)->图像附件引用:
        '''把线上字典或已构造的引用收成 图像附件引用。

        图片块上的 attachment 是线路字典，调用方不必各自再转一次。
        '''
        if isinstance(引用,图像附件引用):
            return 引用
        return 图像附件引用.从原始(引用)

    @staticmethod
    def 收文件引用(引用:object)->文件附件引用:
        '把线上字典或已构造的文件引用收成 文件附件引用'
        if isinstance(引用,文件附件引用):
            return 引用
        return 文件附件引用.从原始(引用)


class 本地附件配置(BaseModel):
    'cordis.yml 里的主目录与各上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    主目录:str|None=Field(None,alias='dshHome',description='Harness 用户数据根')
    单图最大字节:int=Field(50*1024*1024,alias='maxImageBytes',ge=1,description='单图字节上限')
    每消息最大张数:int=Field(20,alias='maxImagesPerMessage',ge=1,description='单条消息的图片张数上限')
    每消息最大字节:int=Field(200*1024*1024,alias='maxMessageImageBytes',ge=1,description='单条消息的图片总字节上限')
    最大像素:int=Field(64_000_000,alias='maxImagePixels',ge=1,description='单图总像素上限')
    最大边长:int=Field(65535,alias='maxImageDimension',ge=1,description='单图单边像素上限，JPEG 能携带的最长边')
    规范化最大像素:int=Field(2048*2048,alias='normalizedImageMaxPixels',ge=1,description='规范化后的总像素预算')
    规范化最大边长:int=Field(8192,alias='normalizedImageMaxDimension',ge=1,description='规范化后的长边上限')
    规范化最大字节:int=Field(4*1024*1024,alias='normalizedImageMaxBytes',ge=1,description='规范化编码的字节目标')
    压缩并发度:int=Field(2,alias='imageCompressionConcurrency',ge=1,le=8,description='并发图像变换数')
    最小缩小因子:float=Field(1.1,alias='requestImageMinShrinkFactor',gt=1,description='请求图像缩小的最小因子')
    字节余量:float=Field(0.95,alias='requestImageByteHeadroom',gt=0,le=1,description='请求图像字节预算的余量比例')

    @property
    def 限额(自身)->图像附件限额:
        '保存图像时用的五项上限'
        return 图像附件限额(自身.单图最大字节,自身.每消息最大张数,自身.每消息最大字节,自身.最大像素,自身.最大边长,图像媒体类型)

    @property
    def 策略(自身)->规范化策略:
        '落盘前规范化的像素、长边与字节目标'
        return 规范化策略(自身.规范化最大像素,自身.规范化最大边长,自身.规范化最大字节)

    @property
    def 缩放策略(自身)->请求图像缩放策略:
        '请求图像超限后缩小的控制'
        return 请求图像缩放策略(自身.最小缩小因子,自身.字节余量)


class 本地附件插件(本地附件库,附件插件):
    '持久化内容寻址本地附件存储。字节旅程归 本地附件库，本类只加压缩槽与请求去重'
    Config=本地附件配置
    依赖=['内容寻址存储']
    def __init__(自身,上下文:上下文,配置值:本地附件配置):
        '对象库由 内容寻址存储 插件提供。限额与策略来自已校验配置'
        主目录=主目录路径工具.解析主目录(配置值.主目录)
        本地附件库.__init__(自身,上下文.内容寻址存储,配置值.限额,配置值.策略,主目录路径工具.缓存路径({'dshHome':主目录},'附件','模型可见'))
        附件插件.__init__(自身,上下文)
        自身.请求缓存=请求图像缓存(主目录路径工具.缓存路径({'dshHome':主目录},'附件'),配置值.缩放策略)
        自身.压缩=压缩限流器(配置值.压缩并发度)
        自身.请求飞行={}
        自身.飞行锁=threading.Lock()

    def 保存图像批次(自身,输入列表:list)->tuple:
        '按输入顺序准备并耐久提交'
        附件插件._校验图像批次(自身,输入列表)
        准备结果列表=[]
        for 项 in 输入列表:
            def 准备此项(当前:保存图像附件=项):
                return 本地附件库.准备图像(自身,当前)
            准备结果列表.append(自身.压缩.运行(准备此项))#并行准备受限于槽
        引用列表=[]
        for 准备结果 in 准备结果列表:
            引用列表.append(自身.提交图像(准备结果))
        return tuple(引用列表)

    def 保存图像(自身,输入:保存图像附件)->图像附件引用:
        '准备后耐久提交这一张'
        def 准备本图():
            return 本地附件库.准备图像(自身,输入)
        return 自身.提交图像(自身.压缩.运行(准备本图))

    def 保存文件(自身,输入:保存文件附件)->文件附件引用:
        '按原字节提交一份文件'
        return 本地附件库.保存文件(自身,输入.数据,输入.名称)

    def 保存文件流(自身,输入:保存文件流附件)->文件附件引用:
        '按块收齐后提交。对象库只收完整字节，所以整份文件在内存里过一遍'
        缓冲区=bytearray()
        for 字节块 in 输入.数据:
            缓冲区+=字节块
        return 本地附件库.保存文件(自身,bytes(缓冲区),输入.名称)

    def 读取图像(自身,引用:图像附件引用)->已存储图像:
        '按引用读回图像；线上字典在这里收成引用对象'
        return 本地附件库.读取图像(自身,引用工具.收引用(引用))

    def 图像宿主路径(自身,引用:图像附件引用)->str:
        '规范化图像在磁盘上的绝对路径；线上字典在这里收成引用对象'
        return 本地附件库.图像宿主路径(自身,引用工具.收引用(引用))

    def 读取文件流(自身,引用:文件附件引用):
        '按有界块读回原字节文件；线上字典在这里收成引用对象'
        return 本地附件库.读取文件流(自身,引用工具.收文件引用(引用))

    def 文件宿主路径(自身,引用:文件附件引用)->str:
        '原字节文件在对象库里的绝对路径；线上字典在这里收成引用对象'
        return 本地附件库.文件宿主路径(自身,引用工具.收文件引用(引用))

    def 读取图像请求(自身,引用:图像附件引用,目标:图像请求目标)->请求图像附件:
        '请求版本的去重入口；线上字典在这里收成引用对象'
        return 自身.请求版本(引用,目标,None)

    def 请求版本(自身,引用:图像附件引用,目标:图像请求目标,已存储:已存储图像|None)->请求图像附件:
        '带去重的请求版本'
        引用=引用工具.收引用(引用)
        键=str(自身.请求缓存.变体标识(引用,目标))
        with 自身.飞行锁:
            操作=自身.请求飞行[键] if 键 in 自身.请求飞行 else None
            if 操作 is None:
                def 启动()->请求图像附件:
                    def 读()->请求图像附件:
                        存储图像=已存储 if 已存储 is not None else 本地附件库.读取图像(自身,引用)
                        return 自身.请求缓存.读取(存储图像,目标)
                    return 自身.压缩.运行(读)
                操作=共享请求(启动)
                自身.请求飞行[键]=操作
                def 清理():
                    '完成后清理飞行表'
                    with 自身.飞行锁:
                        if 键 in 自身.请求飞行 and 自身.请求飞行[键] is 操作:#仍是本次
                            del 自身.请求飞行[键]
                def 等完再清理():
                    try:
                        操作.等待()
                    finally:
                        清理()
                threading.Thread(target=等完再清理,daemon=True).start()
        return 操作.等待()

default=本地附件插件
