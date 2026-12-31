'脚本环境登记表。宿主入口没有行为，这个服务就是插件'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from ...依赖.cordis import 服务
lazy from . import 异常
lazy from .异常 import 脚本域错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['异常','脚本域插件']


class 脚本域插件(服务):
    '已登记的执行环境提供方。创建出来的环境归调用方'
    def __init__(自身,上下文:上下文):
        '以 scriptRealms 登记'
        super().__init__(上下文,'scriptRealms')
        自身.工厂表={}

    def 登记(自身,提供方名称:str,工厂:dict)->可调用:
        '登记提供方，不创建环境。重名拒绝。返回的拆除器只卸这一次'
        def 执行()->可调用:
            '放进表，作用域结束时删掉'
            if 提供方名称 in 自身.工厂表:
                raise RuntimeError('脚本域：提供方 '+json.dumps(提供方名称,ensure_ascii=False)+' 已经登记')
            自身.工厂表[提供方名称]=工厂
            def 拆除():
                del 自身.工厂表[提供方名称]
            return 拆除
        return 自身.ctx.副作用(执行,'scriptRealms.register('+json.dumps(提供方名称,ensure_ascii=False)+')')

    def 创建(自身,提供方名称:str,选项:dict)->object:
        '向已登记的提供方要环境。不接收取消信号'
        if 提供方名称 not in 自身.工厂表:
            raise 脚本域错误(
                'create',
                选项['id'],
                '脚本域：提供方 '+json.dumps(提供方名称,ensure_ascii=False)+' 还没有登记',
            )
        return 自身.工厂表[提供方名称]['create'](选项)

    register=登记
    create=创建

default=脚本域插件
