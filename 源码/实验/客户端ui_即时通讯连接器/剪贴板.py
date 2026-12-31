'把平台给的链接交给浏览器，以及把文本交给这一页的剪贴板'
from __future__ import annotations
lazy from ...客户端.样式工具 import 剪贴板工具
lazy from ...客户端.ui_入口 import 发起页

__all__=['剪贴板工具']


class 剪贴板工具:
    '平台外链与页面剪贴板的动作入口'

    @staticmethod
    def 打开外链(地址:str):
        '在新浏览上下文打开，不把本页交给它'
        页=发起页()
        页.窗口.open(地址,'_blank','noopener,noreferrer')

    @staticmethod
    def 复制文本(文本:str)->bool:
        '写进发起这一页的剪贴板。宿主拒收时返回 False'
        return 剪贴板工具.写剪贴板(文本)
