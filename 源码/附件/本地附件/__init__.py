'本地磁盘附件存储后端'
import os,threading
from dataclasses import dataclass as 数据类
from ...工具.主目录路径 import 解析主目录,缓存路径
from ..附件 import 附件插件,图像媒体类型,图像附件限额,规范化策略
from .压缩限流 import 压缩限流器
from .存储 import (
    提交已准备图像文件,准备图像文件,读取图像文件,校验图像文件,
    规范化图像路径,保存图像文件,读入图像引用,
)
from .规范化 import 能否直通规范化,规范化图像
from .请求图像 import 读取请求图像文件,请求图像变体标识
from . import (
    编码,
    图像,
    异常,
    锐化,
)
__all__=[
    '默认最大图像字节','默认每消息最大图像数','默认每消息最大图像总字节',
    '默认最大图像像素','默认最大图像边长','默认规范化图像最大像素',
    '默认规范化图像最大边长','默认规范化图像最大字节',
    '默认图像压缩并发度','最大图像压缩并发度',
    '本地附件配置','能否直通规范化',
    '提交已准备图像文件','准备图像文件','读取图像文件','保存图像文件','校验图像文件',
    '读取请求图像文件','请求图像变体标识',
    '本地附件插件',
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

@数据类
class 本地附件配置:
    '加载器校验之后的本地存储配置'
    主目录:str
    限额:图像附件限额
    策略:规范化策略
    压缩并发度:int

class 本地附件配置模式:
    'cordis.yml 里的数字和主目录。缺省用上面的默认值'
    def 校验数据(自身,数据):
        '缺省当空对象。布尔和小于 1 的数拒绝'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise TypeError('attachment-local: 配置必须是对象')
        def 取正整数(键,默认,上限=None):
            值=默认 if 键 not in 数据 or 数据[键] is None else 数据[键]
            if isinstance(值,bool) or not isinstance(值,int) or 值<1 or (上限 is not None and 值>上限):
                raise TypeError(f'attachment-local：{键} 必须是正整数')
            return 值
        主目录=数据['dshHome'] if 'dshHome' in 数据 else None
        if 主目录 is not None and not isinstance(主目录,str):
            raise TypeError('attachment-local: dshHome 必须是字符串')
        限额=图像附件限额(
            取正整数('maxImageBytes',默认最大图像字节),
            取正整数('maxImagesPerMessage',默认每消息最大图像数),
            取正整数('maxMessageImageBytes',默认每消息最大图像总字节),
            取正整数('maxImagePixels',默认最大图像像素),
            取正整数('maxImageDimension',默认最大图像边长),
            图像媒体类型,
        )
        策略=规范化策略(
            取正整数('normalizedImageMaxPixels',默认规范化图像最大像素),
            取正整数('normalizedImageMaxDimension',默认规范化图像最大边长),
            取正整数('normalizedImageMaxBytes',默认规范化图像最大字节),
        )
        并发度=取正整数('imageCompressionConcurrency',默认图像压缩并发度,最大图像压缩并发度)
        return 本地附件配置(主目录,限额,策略,并发度)

配置=本地附件配置模式()

class 共享请求:
    '同一变体键上的并发请求去重'
    def __init__(自身,启动):
        '在后台线程跑启动函数，把结果或错误交给等待者'
        自身.锁=threading.Lock()
        自身.完成=threading.Event()
        自身.结果=None
        自身.错误=None
        自身.已结算=False
        自身.等待者=0
        def 执行共享启动():
            try:
                自身.结果=启动()
            except BaseException as 错误:
                自身.错误=错误
            finally:
                with 自身.锁:
                    自身.已结算=True
                自身.完成.set()
        threading.Thread(target=执行共享启动,daemon=True).start()

    def 等待(自身,信号=None):
        '等到共享请求结束。有错误就原样抛出'
        with 自身.锁:
            自身.等待者+=1
        自身.完成.wait()
        with 自身.锁:
            自身.等待者-=1
        if 自身.错误 is not None:
            raise 自身.错误
        return 自身.结果

class 本地附件插件(附件插件):
    '持久化内容寻址本地附件存储'
    Config=配置
    def __init__(自身,上下文,配置值):
        '根目录、限额和规范化策略都来自已经校验的配置'
        super().__init__(上下文)
        if not isinstance(配置值,本地附件配置):
            raise TypeError('attachment-local: 配置必须先经过校验')
        主目录=解析主目录(配置值.主目录)
        自身.根=os.path.join(主目录,'附件','v1')
        自身.缓存根=缓存路径({'dshHome':主目录},'附件')
        自身.限额=配置值.限额
        自身.策略=配置值.策略
        自身.图像压缩并发度值=配置值.压缩并发度
        自身.压缩=压缩限流器(配置值.压缩并发度)
        自身.请求飞行={}
        自身.飞行锁=threading.Lock()

    @property
    def 图像限额(自身):
        return 自身.限额

    @property
    def imageLimits(自身):
        '线路字段沿用上游 ImageAttachmentLimits，界面按这些键读'
        return 自身.限额.组字典()

    @property
    def 规范化策略(自身):
        '提供者无关规范化策略'
        return 自身.策略

    @property
    def 图像压缩并发度(自身):
        return 自身.图像压缩并发度值

    def 校验图像(自身,输入):
        '在压缩槽里校验这一张'
        def 校验本图():
            return 校验图像文件(输入,自身.限额,自身.策略)
        return 自身.压缩.运行(校验本图)

    def 保存图像批次(自身,输入列表):
        '按输入顺序准备并耐久提交'
        super()._校验图像批次(输入列表)
        准备结果列表=[]
        for 项 in 输入列表:
            def 准备此项(当前=项):
                return 准备图像文件(当前,自身.限额,自身.策略)
            准备结果列表.append(自身.压缩.运行(准备此项))#并行准备受限于槽
        引用列表=[]
        for 准备结果 in 准备结果列表:
            引用列表.append(提交已准备图像文件(自身.根,准备结果))
        return 引用列表

    def 保存图像(自身,输入):
        '准备后耐久提交这一张'
        def 准备本图():
            return 准备图像文件(输入,自身.限额,自身.策略)
        准备结果=自身.压缩.运行(准备本图)
        return 提交已准备图像文件(自身.根,准备结果)

    def 读取图像(自身,引用,信号=None):
        return 读取图像文件(自身.根,读入图像引用(引用))

    def 图像宿主路径(自身,引用):
        return 规范化图像路径(自身.根,读入图像引用(引用))#绝对路径

    def 读取图像请求(自身,引用,目标,信号=None):
        return 自身.请求版本(读入图像引用(引用),目标,None,信号)#去重入口

    def 请求版本(自身,引用,目标,已存储,信号):
        '带去重的请求版本'
        变体标识=请求图像变体标识(引用,目标)
        键=str(变体标识)
        with 自身.飞行锁:
            操作=自身.请求飞行[键] if 键 in 自身.请求飞行 else None
            if 操作 is None:
                def 启动():
                    def 读():
                        '引用在这里已是图像附件引用对象，不再走按 dict 读入的公开读取口'
                        存储=已存储 if 已存储 is not None else 读取图像文件(自身.根,引用)
                        return 读取请求图像文件(自身.缓存根,存储,目标)
                    return 自身.压缩.运行(读)
                操作=共享请求(启动)
                自身.请求飞行[键]=操作
                def 清理():
                    '完成后清理飞行表'
                    with 自身.飞行锁:
                        if 键 in 自身.请求飞行 and 自身.请求飞行[键] is 操作:#仍是本次
                            del 自身.请求飞行[键]
                def 等完再清理():
                    操作.完成.wait()
                    清理()
                threading.Thread(target=等完再清理,daemon=True).start()
        return 操作.等待(信号)

default=本地附件插件
