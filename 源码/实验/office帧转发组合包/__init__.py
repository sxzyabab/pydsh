'''Office 只读预览组合包。

让 Web 组合的 frame-forwarding 行在自动电脑操作关闭时也能提供帧转发，
并加载 Office 预览插件。桌面提供共享纹理，Office 预览与窗口投屏共用一个接收器。'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['office帧转发组合包插件','包名','组合行']

包名='@deepseek-ai/dsh-office-frame-forwarding-bundle'

组合行=(
    {'name':'@deepseek-ai/dsh-frame-forwarding','id':'frame-forwarding'},
    {'name':'@deepseek-ai/dsh-client-ui-office-frame-forwarding','id':'office-frame-forwarding'},
)


class office帧转发组合包插件:
    '挂载帧转发与 Office 预览两行'
    依赖=['frameForwarding','officePreview']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '两行由组合包清单插入，这里只做启动期核对'
        if 自身.上下文.获取服务('frameForwarding',False) is None:
            raise RuntimeError('Office 预览组合包需要 frame-forwarding 行')
        if 自身.上下文.获取服务('officePreview',False) is None:
            raise RuntimeError('Office 预览组合包需要 office-frame-forwarding 行')


default=office帧转发组合包插件
