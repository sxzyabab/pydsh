'按原始字节传递，并按平台选择保存或剪贴板'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import queue
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import a
from pywebbridge.js import new as 新建
from ...工具.文件拖拽 import 解析拖拽文件名
from .异常 import 文件动作错误
if 仅类型检查:
    from ..ui_入口 import 页面

__all__=[
    '导出文件名','文件来源','保存结果','读保存结果','浏览器文件动作',
]

允许协议=('http:','https:','blob:','data:','dsh-app:')#浏览器能直接取的来源


@数据类(frozen=True)
class 文件来源:
    '''一次原始内容的来源。
    网址必须是原件，不是缩略图。
    读取有值时优先走它：那是资源持有方给的授权读取，例如会话文件。
    名称为 None 表示没有建议名；媒体类型是空串表示未知。'''
    网址:str
    名称:str|None=None
    媒体类型:str=''
    读取:可调用|None=None


@数据类(frozen=True)
class 保存结果:
    '''一次保存手势的结果。
    状态只认三种：cancelled 取消、requested 浏览器已接手下载、
    saved 桌面已完成。
    只有 saved 带绝对路径；requested 不表示知道本机保存位置。'''
    状态:str
    路径:str|None=None


def 读保存结果(值:object)->保存结果:
    '''桌面适配器的保存结果只在这里读一次。
    值不是 dict 时抛 文件动作错误。
    status 缺失时抛 KeyError；不是那三种状态时抛 文件动作错误。
    saved 缺 path 或 path 为桥上缺席值时抛 文件动作错误；
    requested 与 cancelled 忽略 path。'''
    if type(值) is not dict:
        raise 文件动作错误('保存结果必须是 dict')
    状态=值['status']
    if 状态=='cancelled' or 状态=='requested':
        return 保存结果(状态=状态)
    if 状态!='saved':
        raise 文件动作错误('保存结果的状态不认识：'+str(状态))
    if 'path' not in 值 or 值['path'] == None:
        raise 文件动作错误('保存结果缺少路径')
    return 保存结果(状态='saved',路径=值['path'])


def 导出文件名(名称:str|None,媒体类型:str)->str:
    '保留兼容后缀，并修掉已知的 MIME 冲突。字节不变'
    if 名称 is None:
        名称='image'
    return 解析拖拽文件名({'name':名称,'mediaType':媒体类型})


class 浏览器文件动作:
    '''浏览器侧的原始字节动作。
    下载只表示已经交给浏览器，不表示知道本机路径。
    canSaveAs 表示桌面适配器能不能弹另存为；浏览器上恒为假。'''
    def __init__(自身,桌面:object=None):
        '桌面适配器可以没有；页面在挂载时交进来'
        自身.桌面=桌面
        自身.页面=None
        自身.下载地址=None
        自身.canSaveAs=桌面 is not None

    def 接上页面(自身,页:页面|None):
        '''挂载把这一页交进来，并按桌面桥决定能不能另存为。
        没有页面时抛 文件动作错误。'''
        if 页 == None:
            raise 文件动作错误('调用方没有传入页面')
        窗口=页.窗口
        自身.页面=窗口
        桥=getattr(窗口,'dshDesktop',None)
        if 桥 == None:
            自身.桌面=None
        else:
            适配器=桥.fileActions
            自身.桌面=None if 适配器 == None else 适配器
        自身.canSaveAs=自身.桌面 is not None

    def 取页(自身)->object:
        '这一页的窗口。还没挂上页面时抛 文件动作错误'
        if 自身.页面 == None:
            raise 文件动作错误('调用方没有传入页面')
        return 自身.页面

    def 读取(自身,来源:文件来源)->object:
        '取原始字节。有授权读取走它，跨源的桌面剪贴板读取走适配器'
        if 来源.读取 is not None:
            return 来源.读取(None)
        窗口=自身.取页()
        地址=新建(窗口.URL,来源.网址)
        协议=地址.protocol
        if 协议 not in 允许协议:
            raise RuntimeError('不支持的来源协议：'+str(协议))
        if 自身.桌面 is not None and 协议 in ('http:','https:'):
            if 地址.origin != 窗口.location.origin:
                内容=自身.桌面.readClipboardImage(地址.href)
                类型=内容['mediaType'] or 来源.媒体类型
                return 新建(窗口.Blob,[内容['bytes']],{'type':类型})
        响应=窗口.fetch(来源.网址,{'referrerPolicy':'no-referrer'})
        if 响应.ok is not True:
            raise RuntimeError('原文件不可用')
        return 响应.blob()

    def 保存(自身,来源:文件来源,模式:str)->保存结果:
        '''保存原件并返回保存结果。
        有桌面适配器时交给它；没有时只发起浏览器下载，返回 requested。
        浏览器上要另存为时抛 RuntimeError。'''
        窗口=自身.取页()
        if 自身.桌面 is not None:
            块=None
            if 来源.读取 is not None:
                块=来源.读取(None)
            if 块 is None:
                地址=来源.网址
            else:
                地址=窗口.URL.createObjectURL(块)
            try:
                请求={'url':地址,'mode':模式}
                if 来源.名称 is not None:
                    请求['name']=来源.名称
                类型=来源.媒体类型
                if 块 is not None:
                    类型=块.type or 来源.媒体类型
                if 类型:
                    请求['mediaType']=类型
                return 读保存结果(自身.桌面.save(请求))
            finally:
                if 块 is not None:
                    窗口.URL.revokeObjectURL(地址)
        if 模式=='saveAs':
            raise RuntimeError('另存为需要桌面端')
        建议=来源.名称
        if 建议 is None and 窗口.URL.canParse(来源.网址):
            段=新建(窗口.URL,来源.网址).pathname.split('/')
            建议=段[-1] if len(段)>0 else None
        块=自身.读取(来源)
        类型=块.type or 来源.媒体类型
        名称=导出文件名(建议,类型)
        地址=窗口.URL.createObjectURL(块)
        if 自身.下载地址 is not None:
            窗口.URL.revokeObjectURL(自身.下载地址)
        自身.下载地址=地址
        #下载锚必须是真的节点：元素描述没有 click，浏览器也只认真节点
        锚=窗口.document.创建元素(a({'href':地址,'download':名称}))
        窗口.document.body.追加子节点(锚)
        锚.click()
        锚.remove()
        return 保存结果(状态='requested')

    def 转成png(自身,块:object)->object:
        '''把任意图片字节转成可粘贴的 PNG。
        用图片元素解码、离屏画布编码，不往页面上建节点。
        解码或编码失败时抛 RuntimeError。'''
        窗口=自身.取页()
        对象地址=窗口.URL.createObjectURL(块)
        图像=窗口.Image()
        图像.src=对象地址
        结果队列=queue.Queue()

        def 失败(错误:object=None):
            '解码或编码失败。桥上的错误可能缺席'
            结果队列.put((False,错误))

        def 成功(值:object):
            '编码完成。没有结果按失败处理'
            if 值 == None:
                失败(RuntimeError('图像转换没有产出'))
            else:
                结果队列.put((True,值))

        def 编码(_:object=None):
            '解码完成后画到离屏画布，再导出 PNG'
            try:
                画布=新建(
                    窗口.OffscreenCanvas,
                    图像.naturalWidth,
                    图像.naturalHeight)
                上下文=画布.getContext('2d')
                if 上下文 == None:
                    raise RuntimeError('图像转换不可用')
                上下文.drawImage(图像,0,0)
                画布.convertToBlob({'type':'image/png'}).then(成功,失败)
            except Exception as 错误:
                失败(错误)

        try:
            图像.decode().then(编码,失败)
            标记,产出=结果队列.get()#浏览器画完才回调，这里等到这一次转换结束
        finally:
            窗口.URL.revokeObjectURL(对象地址)
        if 标记 is not True:
            raise RuntimeError('图像转换失败：'+str(产出))
        return 产出

    def 复制图片(自身,来源:文件来源):
        '读到可粘贴的 PNG 再写入剪贴板'
        块=自身.读取(来源)
        if 块.type != 'image/png':
            块=自身.转成png(块)
        窗口=自身.取页()
        项=新建(窗口.ClipboardItem,{'image/png':块})
        窗口.navigator.clipboard.write([项])

    def 拆除(自身):
        '放掉下载用的对象地址。还没挂页面时什么都不做'
        if 自身.下载地址 is None:
            return
        自身.取页().URL.revokeObjectURL(自身.下载地址)
        自身.下载地址=None

    save=保存
    copyImage=复制图片
    dispose=拆除
