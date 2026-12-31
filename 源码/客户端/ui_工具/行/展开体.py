'一张展开出来的卡。要安放的报卡件与份额，行内自己画的交出描述'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,span
lazy from ...ui_基础界面组件 import 终端块,差异块,检索块,网页块,读块,代码块规格
lazy from ..模型.差异 import 聊天差异最大行数,差异卡
lazy from ..模型.读取 import 聊天读取最大行数,读取卡片
lazy from ..模型.检索 import 聊天检索最大行数,检索材料
lazy from ..模型.终端 import 终端读取,终端卡片
lazy from ..模型.工具行材料 import 工具行材料读取
lazy from ..模型.提问 import 提问解析
lazy from ..模型.详情形状 import 详情卡
lazy from ..模型.图像 import 图像材料
lazy from ..模型.网页 import 网页材料
lazy from .卡片 import 提问卡节点,详情卡节点
lazy from .样式_工具行 import 样式模块
if 仅类型检查:
    from .工具行 import 工具行

__all__=[
    '展开体','提问体','终端体','差异体','读取体','图像体','检索体',
    '网页体','详情体','代码体','输入输出体','差异合计',
    '终端正文类名','差异正文类名','读取正文类名','检索正文类名',
    '网页正文类名','代码正文类名',
]

终端正文类名='terminalBody'
差异正文类名='diffBody'
读取正文类名='readBody'
检索正文类名='searchBody'
网页正文类名='webBody'
代码正文类名='codeBody'
代码语言='typescript'
复制文字='复制'
输入标签='输入'
输出标签='输出'
图片子槽='tool.call.images'
图片对齐='start'


@数据类(frozen=True)
class 差异合计:
    '摘要尾部的增减行数'
    增加行数:int
    删除行数:int

    @classmethod
    def 计算(类,差异列:tuple)->差异合计:
        '整段替换时的增减行数。结构化补丁在差异块里，这里没有'
        增=0
        删=0
        for 差异 in 差异列:
            删=删+工具行材料读取.计算文本行数(差异.旧文)
            增=增+工具行材料读取.计算文本行数(差异.新文)
        return 类(增加行数=增,删除行数=删)


class 展开体:
    '''一张展开出来的卡。

    要由渲染器建根的那几种报 卡件 与 份额；行内画的那几种 卡件 为 None，
    自己交出描述。

    算差异行数与详情正文的两处判定靠类属性，不在调用方那里 isinstance 探测。'''
    卡件=None
    算差异行数=False
    是详情卡=False

    def 计算份额(自身)->dict:
        '交给卡件的份额。跨组件边界，键名是组件协议原文'
        return {}

    def 计算描述(自身,行节点:工具行)->list:
        '行内画的那几种覆盖这里。默认把渲染器建好的卡件坑放进来'
        坑=行节点.取坑('体')
        return [] if 坑 == None else [坑]


@数据类(frozen=True)
class 提问体(展开体):
    '提问记录卡，材料是外部转录卡'
    提问卡材料:dict

    def 计算描述(自身,行节点:工具行)->list:
        return [提问卡节点(提问解析.解析提问卡(自身.提问卡材料))]


@数据类(frozen=True)
class 终端体(展开体):
    '终端输出。结算后整段显示，不再折叠'
    卡件=终端块
    卡片:终端卡片

    def 计算份额(自身)->dict:
        return {**自身.卡片.计算份额(),'maxLines':None,
            'labels':终端读取.计算块文案(),'class':终端正文类名}


@数据类(frozen=True)
class 差异体(展开体):
    '已应用的差异。聊天里只留前几行'
    卡件=差异块
    算差异行数=True
    差异卡:差异卡

    def 计算份额(自身)->dict:
        return {**自身.差异卡.计算份额(),'maxLines':聊天差异最大行数,'class':差异正文类名}


@数据类(frozen=True)
class 读取体(展开体):
    '一次读取的窗口'
    卡件=读块
    读取卡片:读取卡片

    def 计算份额(自身)->dict:
        return {**自身.读取卡片.计算份额(),'maxLines':聊天读取最大行数,'class':读取正文类名}


@数据类(frozen=True)
class 检索体(展开体):
    '检索结果与被截断后的恢复定位'
    卡件=检索块
    检索材料:检索材料

    def 计算份额(自身)->dict:
        return {**自身.检索材料.计算份额(),'maxLines':聊天检索最大行数,'class':检索正文类名}

    def 计算描述(自身,行节点:工具行)->list:
        '卡件之外，被截断的恢复定位接在下面'
        子=list(展开体.计算描述(自身,行节点))
        if 自身.检索材料.恢复提示 is not None:
            子.append(div({'data-dsh-css':样式模块,'class':'searchRecovery'},
                自身.检索材料.恢复提示))
        return 子


@数据类(frozen=True)
class 网页体(展开体):
    '网页搜索或获取的结果'
    卡件=网页块
    网页材料:网页材料

    def 计算份额(自身)->dict:
        return {**自身.网页材料.计算份额(),'class':网页正文类名}


@数据类(frozen=True)
class 详情体(展开体):
    '已记录字段与列表'
    是详情卡=True
    材料:详情卡
    可检视:bool
    打开文件:object

    def 计算描述(自身,行节点:工具行)->list:
        return [详情卡节点(自身.材料,自身.可检视,自身.打开文件)]


@数据类(frozen=True)
class 图像体(展开体):
    '图像结果。图库走 tool.call.images 子槽，行内自己画'
    图像材料:图像材料
    渲染槽:可调用
    载图:object

    def 计算描述(自身,行节点:工具行)->list:
        '图库、路径与每张图的尺寸'
        子=[]
        画廊=自身.渲染槽(图片子槽,{
            'images':[{'attachment':附件.计算份额()} for 附件 in 自身.图像材料.附件列],
            'loadImage':自身.载图,
            'align':图片对齐,
        })
        if 画廊 != None:
            子.append(画廊)
        元子=[div({},自身.图像材料.路径)]
        for 附件 in 自身.图像材料.附件列:
            元子.append(div({},附件.尺寸文字()))
        子.append(div({'data-dsh-css':样式模块,'class':'imageMeta'},*元子))
        if 自身.图像材料.额外文 is not None:
            子.append(div({'data-dsh-css':样式模块,'class':'imageExtra'},
                自身.图像材料.额外文))
        return [div({'data-dsh-css':样式模块,'class':'imageBody'},*子)]


@数据类(frozen=True)
class 代码体(展开体):
    '程序调用的程序本身'
    代码:str

    def 计算描述(自身,行节点:工具行)->list:
        '代码块放在可滚动盒里'
        return [div({'data-dsh-css':样式模块,'class':'bodyScroll'},
            代码块规格.描述({
                'code':自身.代码,
                'lang':代码语言,
                'copyLabel':复制文字,
                'class':代码正文类名,
            }))]


@数据类(frozen=True)
class 输入输出体(展开体):
    '通用调用的输入与输出。失败只影响输出配色'
    输入:str|None
    输出:str|None
    失败:bool

    def 计算描述(自身,行节点:工具行)->list:
        '输入段、可选分隔与输出段'
        盒=[]
        if 自身.输入 is not None:
            盒.append(div(
                {'data-dsh-css':样式模块,'class':'ioSection'},
                span({'data-dsh-css':样式模块,'class':'ioLabel'},输入标签),
                span({'data-dsh-css':样式模块,'class':'ioText'},自身.输入),
            ))
        if 自身.输入 is not None and 自身.输出 is not None:
            盒.append(span({'data-dsh-css':样式模块,'class':'ioDivider'}))
        if 自身.输出 is not None:
            输出属性={'data-dsh-css':样式模块,'class':'ioText'}
            if 自身.失败:
                输出属性['data-error']=''
            盒.append(div(
                {'data-dsh-css':样式模块,'class':'ioSection'},
                span({'data-dsh-css':样式模块,'class':'ioLabel'},输出标签),
                span(输出属性,自身.输出),
            ))
        return [div({'data-dsh-css':样式模块,'class':'ioCard'},*盒)]
