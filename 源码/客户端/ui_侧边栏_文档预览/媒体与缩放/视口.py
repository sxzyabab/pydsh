'缩放视口：整份缩放状态写进根，正文与控件都在这一棵描述里'
from __future__ import annotations
lazy from pywebbridge.元素 import div,section
lazy from ...ui_基础界面组件 import 组件
lazy from .类型 import 适应宽度,最大固定缩放,最小固定缩放
lazy from .控件 import 缩放控件
lazy from ..缩放.样式_视口 import 样式模块,所有样式

__all__=['缩放视口','缩放表面类名','样式模块','所有样式']

缩放表面类名='surface'
控件露出高度=72


class 缩放视口(组件):
    '缩放控件和缩放比例。整份状态每轮写进根'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '记下模式与当前比例'
        super().__init__(属性)
        自身.模式=适应宽度.get('kind','fit-width')
        自身.当前缩放=1
        自身.控件可见=False

    def 子组件(自身)->tuple:
        '缩放控件占一坑'
        return (('控件',缩放控件,{
            'zoom':自身.当前缩放,
            'fitWidth':自身.模式=='fit-width',
            'labels':自身.属性['labels'],
            'visible':自身.控件可见,
            'onZoom':自身.设缩放,
            'onFitWidth':自身.适应宽,
            'onActiveChange':自身.控件活动变了,
        }),)

    def 设缩放(自身,下个:float):
        '落成固定比例'
        if 下个>最大固定缩放:
            下个=最大固定缩放
        if 下个<最小固定缩放:
            下个=最小固定缩放
        自身.当前缩放=下个
        自身.模式='fixed'
        自身.属性['onPreference']({'kind':'fixed','scale':下个})
        自身.刷新()

    def 适应宽(自身):
        '改回适应宽度。宽度由容器给出，不再量内容固有宽度'
        自身.模式='fit-width'
        自身.当前缩放=1
        自身.属性['onPreference'](适应宽度)
        自身.刷新()

    def 控件活动变了(自身,活动:object):
        '菜单或悬停打开时保持露出'
        自身.控件可见=活动 is True
        自身.刷新()

    def 渲染(自身)->object:
        '滚动口、露出区与浮动控件。滚动位置归零是已认的代价'
        #这一轮偏好先落到模式和比例上
        属性=自身.属性
        偏好=属性.get('preference') or 适应宽度
        if 偏好.get('kind')=='fit-width':
            自身.模式='fit-width'
            自身.当前缩放=1
        else:
            自身.模式='fixed'
            自身.当前缩放=偏好.get('scale',1)

        #调用方的正文只放进滚动口
        子=[div({
            'class':'scrollport',
            'data-dsh-css':样式模块,
            'data-document-zoom-scrollport':'',
        },属性.get('children'))]

        #后两段不进滚动口
        子.append(div({
            'class':'revealZone',
            'data-dsh-css':样式模块,
            'data-document-zoom-reveal-zone':'',
            'aria-hidden':'true',
        }))
        子.append(自身.取坑('控件'))

        #宽度计算要的模式和比例写在根的 style 上
        return section({
            'class':'frame',
            'data-dsh-css':样式模块,
            'data-document-zoom-frame':'',
            'data-document-zoom-mode':自身.模式,
            'style':{
                '--document-zoom':str(自身.当前缩放),
                '--document-zoom-reveal-height':str(控件露出高度)+'px',
            },
        },*子)
