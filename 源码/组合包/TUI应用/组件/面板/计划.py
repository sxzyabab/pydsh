'''计划面板。只画计划状态与正文'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...绘制.宽度 import 宽度工具
if 仅类型检查:
    from ...绘制.画布 import 画布
    from ...绘制.区域 import 区域
    from .采集 import 计划数据

__all__=['计划面板']

class 计划面板:
    '计划模式状态与正文'
    名='计划'

    @staticmethod
    def 画(画布:画布,区域:区域,数据:计划数据):
        '标题行、正文'
        if not 数据.有服务:
            画布.写文本(区域.顶边,区域.左边,'没有 planMode 服务',('次要',))
            return
        if 数据.待决 is True:
            文案,样式='待审 · t 取消','强调'
        elif 数据.激活:
            文案,样式='已启用 · t 关闭','成功'
        else:
            文案,样式='未启用 · t 启用','次要'
        画布.写文本(区域.顶边,区域.左边,'计划模式',('粗体',))
        画布.写文本(区域.顶边,区域.左边+8,文案,(样式,))
        if 数据.正文.strip()=='':
            return
        行=区域.顶边+2
        for 段 in 宽度工具.折到宽度(数据.正文,区域.宽度):
            if 行>=区域.顶边+区域.高度:
                break
            画布.写文本(行,区域.左边,段)
            行+=1
