from __future__ import annotations
lazy from ..异常 import 侧边栏浏览器错误
lazy from .样式_浏览器 import 样式模块,所有样式

__all__=['样式模块','所有样式','浏览器样式工具']


def 取窗口(属性:dict|None=None)->object:
    '调用方带来的页面'
    if isinstance(属性,dict) and 属性.get('window') is not None:
        return 属性['window']
    raise 侧边栏浏览器错误('调用方没有传入页面')


class 浏览器样式工具:
    '给浏览器节点挂样式，并按页插入样式表'

    @staticmethod
    def 确保浏览器样式(语法:object):
        '浏览器模块样式按这一页只插一次'
        语法.挂载样式(所有样式)
