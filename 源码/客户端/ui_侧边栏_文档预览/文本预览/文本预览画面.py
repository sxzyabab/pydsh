'文本标签的画面：路径、等待、不可预览、顶栏和正文。全部交描述，不建节点'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,p,span
lazy from pywebbridge.元素.SVG import svg
lazy from ....工具.工作区路径 import 工作区路径工具
lazy from ...ui_基础界面组件 import 文件类型字形,文件类型分类
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 路径显示
lazy from ...ui_基础界面组件 import path
lazy from ..面板.失败行 import 失败行,空失败办法,失败码
lazy from ..样式_文本预览 import 样式模块

__all__=[]

不换行路径=(
    'M2 15H1V1H2V15Z',
    'M12.3535 7.64645C12.5487 7.84171 12.5487 8.15829 12.3535 8.35355L9.85352 10.8535L9.14648 10.1465L10.793 8.5H3.5V7.5H10.793L9.14648 5.85352L9.85352 5.14648L12.3535 7.64645Z',
    'M15 15H14V1H15V15Z',
)
换行路径=(
    'M10.9999 8C10.9999 6.89543 10.1046 6 9 6H4.5V5H9C10.6568 5 11.9999 6.34315 11.9999 8C11.9999 9.65685 10.6568 11 9 11H6.20703L6.85351 11.6465L6.14648 12.3535L4.64652 10.8536C4.45126 10.6583 4.45126 10.3417 4.64652 10.1464L6.14648 8.64648L6.85351 9.35352L6.20703 10H9C10.1046 10 10.9999 9.10457 10.9999 8Z',
    'M2 15H1V1H2V15Z',
    'M15 15H14V1H15V15Z',
)


class 路径字形(svg):
    '换行按钮用的填色字形'
    def __init__(自身,路径列:tuple|list):
        子=[]
        for 路径 in 路径列:
            子.append(path({'d':路径,'fill':'currentColor'}))
        super().__init__({
            'width':'16',
            'height':'16',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
        },*子)


class 路径标签(路径显示):
    '目录淡、文件名亮。悬停可见整段'
    def __init__(自身,路径:str):
        super().__init__(路径,额外属性={
            'style':'margin-right:12px',
            'data-textpreview-path':'',
        })


def 等待描述(元:dict,指示坑:object)->object:
    '还没有桶，或还没选出实现'
    子=[]
    if 元.get('status')=='none':
        子.append(p({
            'data-dsh-css':样式模块,
            'class':'statusLine',
        },'文件资源服务不可用'))
    elif 指示坑 is not None:
        子.append(指示坑)
    return div({
        'data-dsh-css':样式模块,
        'class':'status',
        'data-textpreview-state':'loading',
    },*子)


def 不可预览描述(展示路径:str,文件主:dict|None,头槽:list,空槽:list)->object:
    '已知二进制、没有实现。只留路径、说明，以及交给宿主的动作'
    头子=[路径标签(展示路径)]
    头子.extend(头槽)
    名=工作区路径工具.路径展示拆分(展示路径)['name']
    图=文件类型字形(类别=文件类型分类.分类文件类型(名),尺寸=36,附加类='emptyIcon',样式模块=样式模块)
    空子=[图,p({
        'data-dsh-css':样式模块,
        'class':'emptyLine',
    },'该格式文件暂时无法预览')]
    空子.extend(空槽)
    return div({
        'data-dsh-css':样式模块,
        'class':'preview',
        'data-textpreview-state':'unsupported',
        'data-textpreview-url':展示路径,
    },div({
        'data-dsh-css':样式模块,
        'class':'header',
    },*头子),div({
        'data-dsh-css':样式模块,
        'class':'body',
        'data-textpreview-body':'',
    },div({
        'data-dsh-css':样式模块,
        'class':'empty',
        'data-textpreview-unsupported':'',
    },*空子)))


def 失败尾(失败:object,有内容:bool,展示路径:str,文件主:dict|None,重试:可调用,槽节点:list)->object:
    '失败时的尾块。有内容就一行重试，没有就整块空态'
    #已经有正文时，只在下面加一行重试
    if 有内容:
        钮=button({
            'data-dsh-css':样式模块,
            'class':'action',
            'type':'button',
            'data-textpreview-retry':'',
            '被点击时':重试,
        },'重试')
        return p({
            'data-dsh-css':样式模块,
            'class':'statusLine',
            'data-textpreview-failed':str(失败码(失败) or ''),
        },span({},失败行(失败)),钮)

    #还没有正文：空态，能打开就交给宿主，能重试就放按钮
    名=工作区路径工具.路径展示拆分(展示路径)['name']
    图=文件类型字形(类别=文件类型分类.分类文件类型(名),尺寸=36,附加类='emptyIcon',样式模块=样式模块)
    空子=[图,p({
        'data-dsh-css':样式模块,
        'class':'emptyLine',
    },失败行(失败))]
    办法=空失败办法(失败)
    if 办法=='open' and 文件主 is not None:
        空子.extend(槽节点)
    if 办法=='retry':
        空子.append(button({
            'data-dsh-css':样式模块,
            'class':'retry',
            'type':'button',
            'data-textpreview-retry':'',
            '被点击时':重试,
        },具名图标.刷新14({}),'重试'))
    return div({
        'data-dsh-css':样式模块,
        'class':'empty',
        'data-textpreview-failed':str(失败码(失败) or ''),
    },*空子)


def 重载提示行(文字:str,标记:str,点下:可调用)->object:
    '顶栏上的一条更新提示与它的重载钮。标记区分元数据失败与版本更新'
    属性={
        'data-dsh-css':样式模块,
        'class':'changed',
    }
    属性[标记]=''
    return p(属性,span({},文字),button({
        'data-dsh-css':样式模块,
        'class':'action',
        'type':'button',
        'data-textpreview-reload-now':'',
        '被点击时':点下,
    },'重新载入'))

