'查看者请求的所有者这一侧。寿命、分叉和分派各管一块'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .查看者分叉 import 创建查看者分叉
lazy from .查看者派发 import 创建查看者派发
lazy from .查看者生命周期 import 创建查看者生命周期

__all__=['创建查看者读取']

@数据类(frozen=True)
class 查看者读取面:
    '所有者侧读者交出去的操作'
    回答:object
    关闭分享:object
    复检准入:object
    关闭查看者流:object
    关闭:object

def 创建查看者读取(依赖:dict)->查看者读取面:
    '组装读者。分叉和分派互相调用，只在回答时才问对方'
    寿命=创建查看者生命周期(依赖)
    盒={}
    def 获取分派()->object:
        return 盒['派发']
    盒['分叉']=创建查看者分叉({'deps':依赖,'lifecycle':寿命,'dispatch':获取分派})
    def 获取分叉()->object:
        return 盒['分叉']
    盒['派发']=创建查看者派发({'deps':依赖,'lifecycle':寿命,'fork':获取分叉})
    return 查看者读取面(
        盒['派发'].回答,
        寿命.关闭分享,
        寿命.复检准入,
        寿命.关闭查看者流,
        寿命.关闭,
    )
