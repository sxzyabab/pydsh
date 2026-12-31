'一页的样式册、三个页面观察器，以及量尺寸。都按文档或窗口操作，不碰业务'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy import pywebbridge
lazy from pywebbridge.js import js容器
if 仅类型检查:
    from .样式编译 import 样式声明

__all__=[
    '样式册','页面样式工具',
]


################################ 样式册与页面观察器 ################################


class 样式册:
    '一份文档的样式。同一标识只插一次，别的什么都不记'
    def __init__(自身,文档:object):
        自身.文档=文档
        自身.已插样式=set()#这份文档插过的样式标识

    def 挂载(自身,声明:样式声明|list|tuple):
        '声明是一个 样式声明 或它们的序列。同一标识这份文档只插一次，后来的同标识声明直接被丢掉'
        if isinstance(声明,list) or isinstance(声明,tuple):
            for 项 in 声明:
                自身.挂载(项)
            return
        标识=声明.标识
        if 标识 in 自身.已插样式:
            return
        自身.文档.使用css(声明.文本,js容器({'id':标识}))#每份文档各自一份 style
        自身.已插样式.add(标识)


像素前缀匹配=re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)')#CSS 数值的前缀


class 页面样式工具:
    '一页的观察器、尺寸读取与视口顶净空'

    @staticmethod
    def 开尺寸观察(窗口:object,变了:可调用)->object|None:
        '构造这一页的 ResizeObserver。回调里不要重建被观察的节点。没有构造器时返回 None'
        构造=窗口.ResizeObserver#页面没有这个构造器时是 undefined
        if 构造 == None:
            return None
        return pywebbridge.new(构造,变了)

    @staticmethod
    def 听尺寸(窗口:object,变了:可调用,*节点:object)->object|None:
        '这些节点的盒子变了就回调，返回观察器，节点已经 observe 好。不可用时返回 None'
        观察的节点=[节点 for 节点 in 节点 if not (节点 == None)]#undefined 与 None 都算没有
        if len(观察的节点)==0:
            return None
        观察=页面样式工具.开尺寸观察(窗口,变了)
        if 观察 is None:
            return None
        for 节点 in 观察的节点:
            观察.observe(节点)
        return 观察

    @staticmethod
    def 开交叉观察(窗口:object,变了:可调用,选项:object=None)->object|None:
        '构造 IntersectionObserver。选项是页面要同步读的纯数据，按值过去。没有构造器时返回 None'
        构造=窗口.IntersectionObserver#页面没有这个构造器时是 undefined
        if 构造 == None:
            return None
        if 选项 is None:
            return pywebbridge.new(构造,变了)
        return pywebbridge.new(构造,变了,选项)

    @staticmethod
    def 开结构观察(窗口:object,变了:可调用)->object|None:
        '构造 MutationObserver。没有构造器时返回 None'
        构造=窗口.MutationObserver#页面没有这个构造器时是 undefined
        if 构造 == None:
            return None
        return pywebbridge.new(构造,变了)

    @staticmethod
    def 量(节点:object,字段:list)->dict:
        '读节点上的几个尺寸或位置。每个字段一次往返，所以只列真要用的'
        return {键:getattr(节点,键) for 键 in 字段}

    @staticmethod
    def 读像素(原文:object)->float|None:
        '从开头读一个数，读不出就当没有。CSS 值可能带前后空白与单位'
        匹配=像素前缀匹配.match(str(原文).strip())
        if 匹配 is None:
            return None
        return float(匹配.group(0))

    @staticmethod
    def 覆盖层顶边距(窗口:object,最小:int|float)->int|float:
        '覆盖层距视口顶的边距。读这一页窗框的 --dsh-frame-top-clearance，全屏只留 20'
        根=窗口.document.documentElement
        样式=窗口.getComputedStyle(根)
        净空=页面样式工具.读像素(样式.getPropertyValue('--dsh-frame-top-clearance'))
        if 净空 is None:
            return 最小
        if 根.hasAttribute('data-fullscreen'):
            加=0
        else:
            加=净空
        合计=加+20
        if 合计>最小:
            return 合计
        return 最小
