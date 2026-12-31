from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span,text
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_渲染器 import 页面节点工具
lazy from ..样式_消息项 import 样式模块,所有样式

__all__=['用户内容']


@数据类(frozen=True)
class 用户内容规格:
    '消息行内部只读形状。content 缺席则空；列表才算附件；图片一次槽调用且排在文件前，文字槽接收交互与事实。'
    文本:str=''
    附件:tuple=()
    其余:tuple=()
    引用:tuple=()
    可交互:object=None
    事实:object=None
    省略:object=None
    渲染图槽:object=None
    渲染字槽:object=None
    载图:object=None


class 用户内容规格读取:
    '用户消息行内部份额的归一'
    @staticmethod
    def 读用户内容规格(属性:dict)->用户内容规格:
        '份额只在这里读一次，渲染只读字段'
        内容=属性.get('content')
        if type(内容) is not dict:
            内容={}
        原文本=内容.get('text')
        文本=原文本 if type(原文本) is str else ''
        附件=内容.get('attachments')
        其余=内容.get('extraBlocks')
        引用=内容.get('referenceLabels')
        图槽=属性.get('renderSlot')
        字槽=属性.get('renderFactorySlot')
        return 用户内容规格(
            文本=文本,
            附件=tuple(附件) if type(附件) is list else (),
            其余=tuple(其余) if type(其余) is list else (),
            引用=tuple(引用) if type(引用) is list else (),
            可交互=属性.get('interactive'),
            事实=属性.get('facts'),
            省略=属性.get('ellipsis'),
            渲染图槽=图槽 if callable(图槽) else None,
            渲染字槽=字槽 if callable(字槽) else None,
            载图=属性.get('loadImage'),
        )


class 用户内容(组件):
    '调用方自己的消息行里面的文本、附件和引用。不画消息铬'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '附件、气泡和引用，空的段不出现'
        规格=用户内容规格读取.读用户内容规格(自身.属性)
        子=[]
        附件节点=自身.计算附件(规格)
        if len(附件节点)>0:
            子.append(div({
                'class':'attachmentRow',
                'data-dsh-css':样式模块,
                'data-message-attachments':'',
            },*附件节点))
        泡节点=自身.计算泡(规格)
        if len(泡节点)>0:
            子.append(div({
                'class':'bubble',
                'data-dsh-css':样式模块,
            },*泡节点))
        if len(规格.引用)>0:
            文='引用会话 · '+'、'.join(str(项) for 项 in 规格.引用)
            子.append(div({
                'class':'referenceSummary',
                'data-dsh-css':样式模块,
            },text(文)))
        return div({'class':'userStack','data-dsh-css':样式模块},*子)

    def 计算附件(自身,规格:用户内容规格)->list:
        '图片一次交给图片槽，文件逐个成卡。图片槽一页只挂一份，不能逐张调'
        子=[]
        图列=[]
        for 项 in 规格.附件:
            if type(项) is not dict:
                continue
            种类=项.get('type')
            if 种类=='image':
                图列.append(项.get('image'))
            elif 'file' in 项 and type(项['file']) is dict:
                子.append(附件文件卡(项['file']))
        if len(图列)>0:
            子[:0]=自身.计算图(规格,图列)
        return 子

    def 计算图(自身,规格:用户内容规格,图列:list)->list:
        '整组图片交给图片槽，槽缺席时留空'
        槽=规格.渲染图槽
        if not callable(槽):
            return []
        产出=槽('conversation.chat.user.images',{
            'images':图列,
            'loadImage':规格.载图,
            'align':'end',
            'compact':len(图列)>1,
        })
        节点=页面节点工具.收集节点(产出)
        if len(节点)==0:
            return [span({})]
        return 节点

    def 计算泡(自身,规格:用户内容规格)->list:
        '文本与不认识的内容块一起进气泡'
        if 规格.文本=='' and len(规格.其余)==0:
            return []
        子=[] if 规格.文本=='' else 自身.计算文字(规格)
        for 块 in 规格.其余:
            子.append(div({},text('附加内容块')))
        return 子

    def 计算文字(自身,规格:用户内容规格)->list:
        '用户文字槽优先，缺席时退回纯文本'
        槽=规格.渲染字槽
        if not callable(槽):
            return [text(规格.文本)]
        产出=槽('conversation.user.text',{
            'text':规格.文本,
            'facts':规格.事实,
            'interactive':规格.可交互,
            'ellipsis':规格.省略,
        })
        节点=页面节点工具.收集节点(产出)
        if len(节点)==0:
            return [text(规格.文本)]
        return 节点


class 附件文件卡(span):
    '文件名一行，没有图标'

    def __init__(自身,文件:dict):
        名=文件['name'] if 'name' in 文件 and 文件['name'] is not None else ''
        super().__init__({'class':'fileCard','data-dsh-css':样式模块,'title':名},
            span({'class':'fileName','data-dsh-css':样式模块},text(str(名))))
