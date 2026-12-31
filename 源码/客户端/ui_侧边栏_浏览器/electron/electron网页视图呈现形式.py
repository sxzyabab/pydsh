from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..异常 import 侧边栏浏览器错误
lazy from ..视图.浏览器呈现形式 import 浏览器样式工具
lazy from ...ui_基础界面组件 import webview

__all__=['electron网页视图呈现形式']


class electron网页视图呈现形式:
    '在侧栏内容容器里创建和附着 webview，不跟着别的元素量位置'

    def __init__(自身,事件:dict):
        '记下附着和脱离回调'
        自身.事件=事件
        自身.元素=None
        自身.宿主=None

    def 挂载(自身,视口标识:str,页面:object,语法:object)->可调用:
        '附着到已提交的内容容器。返回的函数结束附着并放开宾客'
        if 页面 is None:
            raise 侧边栏浏览器错误('调用方没有传入页面')
        自身.页面=页面
        自身.页面=语法
        文档=页面.document
        浏览器样式工具.确保浏览器样式(语法)
        宿主=文档.按ID查询元素(视口标识)
        if 宿主 is None:
            raise RuntimeError('Electron presentation: content container is not mounted')
        if 自身.宿主 is not None:
            自身.事件['unmounted']()
        自身.宿主=宿主
        自身.事件['mounted']()

        def 摘掉(这次:object=宿主):
            '只结束还挂在这次容器上的附着'
            if 自身.宿主 is not 这次:
                return
            自身.事件['unmounted']()
            自身.宿主=None

        return 摘掉

    def 计算元素(自身,预约:dict)->object:
        '按已批准的宾客预约配置一个尚未附着的 webview'
        if 自身.页面 is None:
            raise 侧边栏浏览器错误('调用方没有传入页面')
        浏览器样式工具.确保浏览器样式(自身.页面)
        return 自身.页面.创建元素(webview({
            'data-dsh-css':'browser',
            'data-sidebar-browser-frame':'webview',
            'name':预约['lease'],
            'partition':预约['partition'],
            'allowpopups':'',
            'src':'about:blank#'+str(预约['lease']),
        }))

    def 呈现(自身,元素:object):
        '把准备好的宾客放进容器，并去掉上一个宾客'
        if 自身.宿主 is None:
            raise RuntimeError('Electron presentation: cannot attach without a content container')
        自身.清空()
        自身.元素=元素
        自身.宿主.append(元素)

    def 展示(自身,标题:str):
        '把观察到的文档标题写成无障碍名称'
        if 自身.元素 is not None:
            自身.元素.setAttribute('aria-label',标题)

    def 清空(自身):
        '只拆掉宾客节点，容器可以继续留给下一个'
        if 自身.元素 is not None:
            自身.元素.remove()
        自身.元素=None

    def 拆除(自身):
        '拆掉宾客节点并放开内容容器'
        自身.清空()
        自身.宿主=None
