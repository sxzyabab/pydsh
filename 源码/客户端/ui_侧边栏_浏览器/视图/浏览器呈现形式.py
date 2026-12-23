from __future__ import annotations
from ..异常 import 侧边栏浏览器错误
from .样式_浏览器 import 样式模块,所有样式

__all__=['样式模块','所有样式','确保浏览器样式','标浏览器']


def 取窗口(属性:dict|None=None)->object:
    '调用方带来的页面'
    if isinstance(属性,dict) and 属性.get('window') is not None:
        return 属性['window']
    raise 侧边栏浏览器错误('调用方没有传入页面')


def 确保浏览器样式(语法:object):
    '浏览器模块样式按这一页只插一次'
    语法.挂载样式(所有样式)


def 标浏览器(节点:object,类名:str|None=None)->object:
    '挂上游类名，再用模块属性接上编译后的选择器'
    if isinstance(类名,str) and 类名!='':
        节点.className=类名
    节点.setAttribute('data-dsh-css',样式模块)
    return 节点
