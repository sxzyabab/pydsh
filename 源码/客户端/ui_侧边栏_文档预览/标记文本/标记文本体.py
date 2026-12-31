'Markdown 正文与前置元数据。正文交给 Markdown 文本组件的坑'
from __future__ import annotations
lazy from pywebbridge.元素 import div,pre
lazy from ...ui_基础界面组件 import Markdown文本
lazy from ...ui_基础界面组件 import 组件
lazy from .前置元数据 import 拆出前置元数据
lazy from .路径图片 import 标记文本图片地址
lazy from .样式_标记文本体 import 样式模块,所有样式

__all__=['标记文本体','标记文本面板','新建标记文本面板','样式模块','所有样式']


def 标记文本体(内容:dict)->dict|None:
    '产出 Markdown 结构，或非文本交付时无'
    if 内容.get('kind')!='text':
        return None
    return {
        'kind':'markdown-body',
        'text':内容['text'],
        'streaming':not 内容['eof'],
        'labels':{
            'code':{'copyLabel':'复制','copiedLabel':'已复制'},
            'footnotes':'脚注',
        },
    }


def _键齐(属性:dict)->bool:
    '内容都在才画'
    return 'content' in 属性


def 新建标记文本面板(属性:dict)->object|None:
    '调用点入口：只按属性交回组件实例'
    if not _键齐(属性):
        return None
    return 标记文本面板(属性)


def 标记标签()->dict:
    '代码块和脚注的中文'
    return {
        'code':{
            'copyLabel':'复制',
            'copiedLabel':'已复制',
            'toolbarLabels':{
                'codeLabel':'代码块',
                'wrapLabel':'自动换行',
                'unwrapLabel':'取消自动换行',
            },
        },
        'footnotes':'脚注',
    }


class 前置块(组件):
    'YAML 前置元数据原文'

    def 渲染(自身)->object:
        '前置块的原文'
        return div({
            'class':'frontmatter',
            'data-document-frontmatter':'',
            'data-dsh-css':样式模块,
        },pre({'class':'frontmatterSource','data-dsh-css':样式模块},
            自身.属性['source']))


class 标记文本面板(组件):
    'Markdown 正文'
    __样式表__=所有样式
    需要页面能力=True#图片地址要这一页的基地址

    def 绝对路径(自身)->object|None:
        '这份文件的绝对路径。没有则 None'
        if '资源' not in 自身.属性 or 'resourceAddress' not in 自身.属性:
            return None
        元=自身.属性['资源'].取源(自身.属性['resourceAddress']).读快照()
        值=元.get('value')
        if 值 is None:
            return None
        return 值.get('absolutePath')

    def 拆正文(自身)->tuple:
        '取出前置元数据与正文。非文本时两者都空'
        内容=自身.属性['content']
        if 内容.get('kind')!='text':
            return None,None
        拆=拆出前置元数据(内容['text'])
        if 拆 is None:
            return None,内容['text']
        return 拆['source'],拆['body']

    def 解析图片(自身,目标:str)->str|None:
        '相对图片贴在这份文件旁边'
        return 标记文本图片地址(
            自身.属性['页面能力'].基地址(),自身.绝对路径(),目标)

    def 子组件(自身)->tuple:
        '前置块与正文各占一坑。非文本时都不建'
        if 自身.属性['content'].get('kind')!='text':
            return ()
        原文,正文=自身.拆正文()
        声明=[]
        if 原文 is not None:
            声明.append(('前置',前置块,{'source':原文}))
        声明.append(('正文',Markdown文本,{
            'text':正文,
            'streaming':not 自身.属性['content'].get('eof'),
            'labels':标记标签(),
            'pathImages':{'resolve':自身.解析图片},
        }))
        return tuple(声明)

    def 渲染(自身)->object:
        '前置块在前，正文在后'
        列=[]
        for 标识 in ('前置','正文'):
            坑=自身.取坑(标识)
            if 坑 != None:
                列.append(坑)
        return div({
            'class':'document',
            'data-document-markdown':'',
            'data-dsh-css':样式模块,
        },*列)
