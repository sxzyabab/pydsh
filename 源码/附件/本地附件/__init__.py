'本地磁盘附件存储后端'
from __future__ import annotations
import os,threading
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from concurrent.futures import Future as 未来结果
from pydantic import BaseModel,ConfigDict,Field
from ...工具.主目录路径 import 解析主目录,缓存路径
from ..附件 import 附件插件,图像媒体类型,图像附件限额,规范化策略,图像附件引用,文件附件引用
from .压缩限流 import 压缩限流器
from .存储 import (
    提交已准备图像文件,准备图像文件,读取图像文件,校验图像文件,
    规范化图像路径,保存图像文件,保存文件原样,保存文件流原样,读取文件流原样,已存文件路径,
)
from .规范化 import 能否直通规范化,规范化图像
from .请求图像 import 读取请求图像文件,请求图像变体标识,请求图像缩放策略
from . import (
    编码,
    图像,
    异常,
    锐化,
    存储,
    规范化,
    请求图像,
    压缩限流,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..附件 import (
        保存图像附件,保存文件附件,保存文件流附件,图像附件引用,文件附件引用,
        已存储图像,图像请求目标,请求图像附件,图像附件限额,规范化策略,
    )
    from .存储 import 已准备图像
__all__=[
    '默认最大图像字节','默认每消息最大图像数','默认每消息最大图像总字节',
    '默认最大图像像素','默认最大图像边长','默认规范化图像最大像素',
    '默认规范化图像最大边长','默认规范化图像最大字节',
    '默认图像压缩并发度','最大图像压缩并发度',
    '本地附件配置','能否直通规范化',
    '提交已准备图像文件','准备图像文件','读取图像文件','保存图像文件','校验图像文件',
    '读取请求图像文件','请求图像变体标识',
    '保存文件原样','保存文件流原样','读取文件流原样','已存文件路径',
    '本地附件插件','收引用','收文件引用',
]

默认最大图像字节=50*1024*1024#单图默认 50MiB，超出直接拒绝，不缩小
默认每消息最大图像数=20
默认每消息最大图像总字节=200*1024*1024#单消息默认 200MiB
默认最大图像像素=64_000_000
默认最大图像边长=65535#默认单边像素上限，JPEG 能携带的最长边
默认规范化图像最大像素=2048*2048
默认规范化图像最大边长=8192
默认规范化图像最大字节=4*1024*1024
默认图像压缩并发度=2
最大图像压缩并发度=8
默认请求图像最小缩小因子=1.1
默认请求图像字节余量=0.95

def 收引用(引用:object)->图像附件引用:
    '''把线上字典或已构造的引用收成 图像附件引用。

    图片块上的 attachment 是线路字典，调用方不必各自再转一次。
    '''
    if isinstance(引用,图像附件引用):
        return 引用
    return 图像附件引用.从原始(引用)

def 收文件引用(引用:object)->文件附件引用:
    '把线上字典或已构造的文件引用收成 文件附件引用'
    if isinstance(引用,文件附件引用):
        return 引用
    return 文件附件引用.从原始(引用)


class 本地附件配置(BaseModel):
    'cordis.yml 里的主目录与各上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    主目录:str|None=Field(None,alias='dshHome',description='Harness 用户数据根')
    单图最大字节:int=Field(默认最大图像字节,alias='maxImageBytes',ge=1,description='单图字节上限')
    每消息最大张数:int=Field(默认每消息最大图像数,alias='maxImagesPerMessage',ge=1,description='单条消息的图片张数上限')
    每消息最大字节:int=Field(默认每消息最大图像总字节,alias='maxMessageImageBytes',ge=1,description='单条消息的图片总字节上限')
    最大像素:int=Field(默认最大图像像素,alias='maxImagePixels',ge=1,description='单图总像素上限')
    最大边长:int=Field(默认最大图像边长,alias='maxImageDimension',ge=1,description='单图单边像素上限')
    规范化最大像素:int=Field(默认规范化图像最大像素,alias='normalizedImageMaxPixels',ge=1,description='规范化后的总像素预算')
    规范化最大边长:int=Field(默认规范化图像最大边长,alias='normalizedImageMaxDimension',ge=1,description='规范化后的长边上限')
    规范化最大字节:int=Field(默认规范化图像最大字节,alias='normalizedImageMaxBytes',ge=1,description='规范化编码的字节目标')
    压缩并发度:int=Field(默认图像压缩并发度,alias='imageCompressionConcurrency',ge=1,le=最大图像压缩并发度,description='并发图像变换数')
    最小缩小因子:float=Field(默认请求图像最小缩小因子,alias='requestImageMinShrinkFactor',gt=1,description='请求图像缩小的最小因子')
    字节余量:float=Field(默认请求图像字节余量,alias='requestImageByteHeadroom',gt=0,le=1,description='请求图像字节预算的余量比例')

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


class 共享请求:
    '同一变体键上的并发请求去重'
    def __init__(自身,启动:可调用):
        '在后台线程跑启动函数，把结果或错误交给等待者'
        自身.未来=未来结果()
        def 执行共享启动():
            try:
                自身.未来.set_result(启动())
            except BaseException as 错误:
                自身.未来.set_exception(错误)
        threading.Thread(target=执行共享启动,daemon=True).start()

    def 等待(自身)->object:
        '等到共享请求结束。有错误就原样抛出'
        return 自身.未来.result()

class 本地附件插件(附件插件):
    '持久化内容寻址本地附件存储'
    Config=本地附件配置
    def __init__(自身,上下文:上下文,配置值:本地附件配置):
        '根目录、限额和规范化策略都来自已经校验的配置'
        super().__init__(上下文)
        主目录=解析主目录(配置值.主目录)
        自身.根=os.path.join(主目录,'附件','v1')
        自身.缓存根=缓存路径({'dshHome':主目录},'附件')
        自身.限额=配置值.限额
        自身.策略=配置值.策略
        自身.图像压缩并发度值=配置值.压缩并发度
        自身.缩放策略=配置值.缩放策略
        自身.压缩=压缩限流器(配置值.压缩并发度)
        自身.请求飞行={}
        自身.飞行锁=threading.Lock()

    @property
    def 图像限额(自身)->图像附件限额:
        return 自身.限额

    @property
    def 规范化策略(自身)->规范化策略:
        '提供者无关规范化策略'
        return 自身.策略

    @property
    def 图像压缩并发度(自身)->int:
        return 自身.图像压缩并发度值

    def 校验图像(自身,输入:保存图像附件):
        '在压缩槽里校验这一张'
        def 校验本图():
            return 校验图像文件(输入,自身.限额,自身.策略)
        return 自身.压缩.运行(校验本图)

    def 保存图像批次(自身,输入列表:list)->tuple:
        '按输入顺序准备并耐久提交'
        super()._校验图像批次(输入列表)
        准备结果列表=[]
        for 项 in 输入列表:
            def 准备此项(当前:保存图像附件=项)->已准备图像:
                return 准备图像文件(当前,自身.限额,自身.策略)
            准备结果列表.append(自身.压缩.运行(准备此项))#并行准备受限于槽
        引用列表=[]
        for 准备结果 in 准备结果列表:
            引用列表.append(提交已准备图像文件(自身.根,准备结果))
        return tuple(引用列表)

    def 保存图像(自身,输入:保存图像附件)->图像附件引用:
        '准备后耐久提交这一张'
        def 准备本图()->已准备图像:
            return 准备图像文件(输入,自身.限额,自身.策略)
        准备结果=自身.压缩.运行(准备本图)
        return 提交已准备图像文件(自身.根,准备结果)

    def 读取图像(自身,引用:图像附件引用)->已存储图像:
        '按引用读回图像；线上字典在这里收成引用对象'
        return 读取图像文件(自身.根,收引用(引用))

    def 图像宿主路径(自身,引用:图像附件引用)->str:
        '规范化图像在磁盘上的绝对路径；线上字典在这里收成引用对象'
        return 规范化图像路径(自身.根,收引用(引用))

    def 保存文件(自身,输入:保存文件附件)->文件附件引用:
        '按原字节提交一份文件'
        return 保存文件原样(自身.根,输入)

    def 保存文件流(自身,输入:保存文件流附件)->文件附件引用:
        '从有界块按原字节提交一份文件'
        return 保存文件流原样(自身.根,输入)

    def 读取文件流(自身,引用:文件附件引用):
        '按有界块读回原字节文件；线上字典在这里收成引用对象'
        return 读取文件流原样(自身.根,收文件引用(引用))

    def 文件宿主路径(自身,引用:文件附件引用)->str:
        '原字节文件在磁盘上的绝对路径；线上字典在这里收成引用对象'
        return 已存文件路径(自身.根,收文件引用(引用))

    def 读取图像请求(自身,引用:图像附件引用,目标:图像请求目标)->请求图像附件:
        '请求版本的去重入口；线上字典在这里收成引用对象'
        return 自身.请求版本(引用,目标,None)

    def 请求版本(自身,引用:图像附件引用,目标:图像请求目标,已存储:已存储图像|None)->请求图像附件:
        '带去重的请求版本'
        引用=收引用(引用)
        变体标识=请求图像变体标识(引用,目标,自身.缩放策略)
        键=str(变体标识)
        with 自身.飞行锁:
            操作=自身.请求飞行[键] if 键 in 自身.请求飞行 else None
            if 操作 is None:
                def 启动()->请求图像附件:
                    def 读()->请求图像附件:
                        存储图像=已存储 if 已存储 is not None else 读取图像文件(自身.根,引用)
                        return 读取请求图像文件(自身.缓存根,存储图像,目标,自身.缩放策略)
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
