from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..异常 import 侧边栏浏览器错误
lazy from pywebbridge.元素 import iframe
lazy from .浏览器呈现形式 import 浏览器样式工具,样式模块

__all__=['网页沙箱令牌','内嵌帧呈现形式']

网页沙箱令牌='allow-scripts allow-forms allow-same-origin allow-popups allow-popups-to-escape-sandbox'


class 内嵌帧呈现形式:
    '持有内嵌帧元素。导航和历史留在内嵌帧实现里'

    def __init__(自身,事件:dict):
        '记下加载和重新挂载回调'
        自身.事件=事件
        自身.宿主=None
        自身.元素=None
        自身.文档=None
        自身.已绘=False

    def 挂载(自身,视口标识:str,页面:object,语法:object)->可调用:
        '把帧放进已提交的视口。返回的函数只摘掉这一次附着'
        if 页面 is None:
            raise 侧边栏浏览器错误('调用方没有传入页面')
        自身.页面=页面
        自身.页面=语法
        文档=页面.document
        浏览器样式工具.确保浏览器样式(语法)
        宿主=文档.按ID查询元素(视口标识)
        if 宿主 is None:
            raise RuntimeError('iframe presentation: viewport is not mounted')
        if 自身.元素 is not None:
            自身.元素.remove()
        自身.元素=None
        自身.宿主=宿主
        if 自身.已绘:
            自身.事件['remounted']()
        else:
            自身.绘制()

        def 摘掉(这次:object=宿主):
            '只摘掉还挂在这次容器上的帧'
            if 自身.宿主 is not 这次:
                return
            if 自身.元素 is not None:
                自身.元素.remove()
            自身.元素=None
            自身.宿主=None

        return 摘掉

    def 展示(自身,文档节点:dict):
        '记下准备好的文档，容器在的时候就画出来'
        自身.文档=文档节点
        自身.绘制()

    def 拆除(自身):
        '去掉元素和留下的呈现数据'
        if 自身.元素 is not None:
            自身.元素.remove()
        自身.元素=None
        自身.宿主=None
        自身.文档=None

    def 绘制(自身):
        '文档和容器都在时重建内嵌帧'
        当前=自身.文档
        宿主=自身.宿主
        if 当前 is None or 宿主 is None:
            return
        if 自身.元素 is not None:
            自身.元素.remove()
        修订=当前['revision']

        def 加载完(事件:object,代:object=修订):
            '只认还挂着的这一代'
            if 自身.元素 is 事件.currentTarget:
                自身.事件['loaded'](代)

        def 加载失败(事件:object,代:object=修订):
            '只认还挂着的这一代'
            if 自身.元素 is 事件.currentTarget:
                自身.事件['failed'](代)

        帧属性={
            'src':当前['target']['url'],
            'title':当前['target']['title'],
            'referrerPolicy':'no-referrer',
            'data-sidebar-browser-frame':'iframe',
        }
        if 当前['sandboxed']:
            帧属性['sandbox']=网页沙箱令牌
        元素=自身.页面.创建元素(iframe(帧属性))
        元素.addEventListener('load',加载完)
        元素.addEventListener('error',加载失败)
        元素.className='frame'
        元素.setAttribute('data-dsh-css',样式模块)
        自身.元素=元素
        自身.已绘=True
        宿主.append(元素)
