'会话存储门面：把生命周期一侧与界面适配一侧合成同一个服务'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....依赖.cordis import 服务
lazy from ..异常 import 会话错误
lazy from .生命周期 import 会话存储内核
lazy from .界面适配 import 会话存储界面
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['会话存储']

class 会话存储(会话存储内核,会话存储界面,服务):
    '''内存会话存储（ctx.sessions）。

    内核一侧管铸造、进入、宣布、脱离、分叉；界面一侧管绑定、占用、检索、列表。
    两边共用附着表与投影列表，但各自只管自己的方法，不互相转发。

    有意不在这里实现持久化——插件订 session/event，并在 session/flush 时落盘
    '''

    def __init__(自身,ctx:上下文):
        '构造存储'
        super().__init__(ctx,'sessions')
        自身._初始化内核()
        自身._初始化界面()

    @property
    def 消息投影列表(自身)->list:
        '脱离回放用的借用定义；贡献存活到登记纤程卸载'
        return 自身.投影列表

    def 登记消息投影(自身,投影:dict)->object:
        '为在线创建、恢复与分叉登记一条事件解释器。卸下后用过它的会话拒绝继续派生'
        for 投影项 in 自身.投影列表:
            if 投影项['type']==投影['type']:
                raise 会话错误(f'消息投影 {投影["type"]!r} 已经登记过')
        def 执行体():
            '挂上定义，卸载时按引用摘掉'
            自身.投影列表.append(投影)
            def 拆除():
                '卸下本条定义'
                for 下标,项 in enumerate(自身.投影列表):
                    if 项 is 投影:
                        自身.投影列表.pop(下标)
                        return
            yield 拆除
        return 自身.ctx.副作用(执行体,'sessions.registerMessageProjection()')


default=会话存储#Cordis 默认导出槽
