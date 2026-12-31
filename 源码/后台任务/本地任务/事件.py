'本地注册表的事件路由：订阅按过滤归档，每次提交向每个匹配监听器投递一次并包含错误'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...内核.作用域 import 匿名条目,上下文作用域标签
lazy from .异常 import 本地任务参数非法
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.作用域 import 作用域层集
    from ..后台任务 import 任务事件

@数据类(frozen=True)
class 订阅过滤:
    '一次订阅声明的事件范围。owners 为 scope 时只收登记作用域下的所有者'
    仅本作用域:bool=False
    所有者:str|None=None

    @classmethod
    def 从过滤(类,过滤:dict|None)->订阅过滤:
        '外部登记方给的字典；两个键都可缺席'
        if 过滤 is None:
            return 类()
        if type(过滤) is not dict:
            raise 本地任务参数非法('订阅过滤必须是对象')
        范围=过滤['owners'] if 'owners' in 过滤 else None
        所有者=过滤['owner'] if 'owner' in 过滤 else None
        return 类(范围=='scope',所有者)

    def 收下(自身,所有者标识:str|None)->bool:
        '限定所有者的订阅只收那一个所有者的；其余一律收下'
        if 自身.所有者 is None or 所有者标识 is None:
            return True
        return 所有者标识==自身.所有者

class 订阅:
    '一次监听：过滤条件和回调。回调在，不做值包装'
    def __init__(自身,过滤:订阅过滤,监听器:可调用):
        '记下过滤与回调'
        自身.过滤=过滤
        自身.监听器=监听器

class 任务层:
    '控制器与 {owners:scope} 订阅所在的作用域层'
    def __init__(自身,_作用域:object=None):
        '建空层'
        自身.控制器=匿名条目()
        自身.作用域订阅=匿名条目()

    def __bool__(自身)->bool:
        '两张表任一有内容，这层就不是空层'
        return bool(自身.控制器) or bool(自身.作用域订阅)

class 任务事件枢纽:
    '{owners:scope} 记在登记层，其余过滤不看层'
    def __init__(自身,层集:作用域层集,警告:可调用):
        '记下层集与监听失败汇'
        自身.层集=层集
        自身.警告=警告
        自身.无作用域=[]

    def 订阅(自身,上下文:上下文,过滤:dict,监听器:可调用)->object:
        '把一次监听登记为 ctx 的副作用'
        订阅项=订阅(订阅过滤.从过滤(过滤),监听器)
        if 订阅项.过滤.仅本作用域:
            def 追加(作用域层:任务层)->object:
                '记入本层作用域订阅'
                return 作用域层.作用域订阅.追加(订阅项)
            return 自身.层集.副作用(上下文,追加,{'标签':'jobs.events.subscribe()'})
        def 执行体()->可调用:
            '登记无作用域订阅'
            自身.无作用域.append(订阅项)
            def 拆除():
                '注销'
                if 订阅项 in 自身.无作用域:
                    自身.无作用域.remove(订阅项)
            return 拆除
        return 上下文.副作用(执行体,'jobs.events.subscribe()')

    def 发出(自身,事件:任务事件,所有者:object):
        '向每个匹配订阅投递一次事件，包含监听失败'
        所有者标识=None if 所有者 is None else 所有者.id
        for 订阅项 in list(自身.无作用域):
            if not 订阅项.过滤.收下(所有者标识):
                continue
            自身.投递(订阅项,事件)
        for 订阅项 in 自身.层集.全局.作用域订阅:
            自身.投递(订阅项,事件)
        作用域=None if 所有者 is None else 上下文作用域标签.读取(所有者.ctx)
        for 作用域层 in 自身.层集.链上层(作用域):
            for 订阅项 in 作用域层.作用域订阅:
                自身.投递(订阅项,事件)

    def 投递(自身,订阅项:订阅,事件:任务事件):
        '包含一次回调'
        try:
            订阅项.监听器(事件)
        except BaseException as 错误:
            自身.警告('jobs：事件监听器在 '+str(事件.种类)+' 上抛出：'+str(错误))

__all__=['订阅过滤','订阅','任务层','任务事件枢纽']
