'账号功能共用的一个原生平台页请求'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['创建平台页','平台页变了']

平台页变了='ui-account/platform-page-changed'#平台页请求换了，本模块 换了 广播


class 平台页通道:
    '''设置页、额度通知和桌面充值共用的一条平台页通道。

    读是方法，打开与关闭是方法，变化由 换了 广播 平台页变了。'''
    def __init__(自身,上下文:上下文):
        '从空请求开始'
        自身.上下文=上下文
        自身.当前=None
        自身.回调=None
        自身.令牌=None

    def 读页面(自身)->dict|None:
        '当前请求。没有页面时是 None'
        return 自身.当前

    def 换了(自身,下一:dict|None):
        '换一份请求并广播'
        自身.当前=下一
        自身.上下文.广播(平台页变了)

    def 打开(自身,页:str,关闭时:可调用)->可调用:
        '新请求先装上，再通知被换掉的业主。旧的放开不能关掉新的'
        先前=自身.回调
        自己={}
        自身.令牌=自己
        自身.回调=关闭时
        自身.换了({'page':页})
        if 先前 is not None:
            先前('superseded')

        def 放开():
            '只清掉仍属于这次请求的页面'
            if 自身.令牌 is not 自己:
                return
            自身.令牌=None
            自身.回调=None
            自身.换了(None)
        return 放开

    def 关闭(自身):
        '用户返回。清掉当前请求并通知业主一次'
        if 自身.当前 is None:
            return
        将退=自身.回调
        自身.令牌=None
        自身.回调=None
        自身.换了(None)
        if 将退 is not None:
            将退('returned')

    def 拆除(自身):
        '插件卸下时丢掉请求，不通知业主'
        自身.令牌=None
        自身.回调=None
        if 自身.当前 is None:
            return
        自身.换了(None)


def 创建平台页(上下文:上下文)->平台页通道:
    '设置页、额度通知和桌面充值都向这一条通道要页面'
    return 平台页通道(上下文)
