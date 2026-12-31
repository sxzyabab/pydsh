'宿主的准入规则（ctx.im.sources）：插件在运行期提供的规则。按提供顺序取第一条命中的规则，命中的聊天才被存下'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .协议 import 准入规则工具
lazy from ...基础设施.通用工具 import 重载运算符
if 仅类型检查:
    from .协议 import 即时通讯配置,准入规则

__all__=['来源登记表']


class 来源登记表:
    '按提供顺序登记准入规则，第一条命中的聊天才被存下'

    def __init__(自身,配置:即时通讯配置,校验:可调用,变化:可调用):
        '校验与变化是宿主回调；配置只读 sourceWaitMs'
        自身.配置=配置
        自身.校验=校验
        自身.变化=变化
        自身.已提供={}
        自身.等待到=None

    def 启动(自身,此刻:int|float):
        '开始为还没提供的规则等一段时间'
        自身.等待到=此刻+自身.配置.来源等待毫秒

    def 等待中(自身,此刻:int|float)->bool:
        '来源不明的待办消息是否还要等它的规则'
        if 自身.等待到 is None:
            return True
        return 此刻<自身.等待到

    def 提供(自身,输入:object)->可调用:
        '加一条准入规则，直到返回的函数撤掉它。已撤回的规则再撤一次是空操作'
        来源=准入规则工具.规范化来源(输入)
        准入规则工具.检查来源标识(来源,来源.标识 in 自身.已提供)
        自身.校验(来源)
        自身.已提供[来源.标识]=来源
        自身.变化(来源,True)
        已撤回=[]

        def 撤回():
            '撤掉这条规则'
            if len(已撤回)>0:
                return
            已撤回.append(True)
            自身.已提供.pop(来源.标识,None)
            自身.变化(来源,False)
        return 撤回

    def 检查(自身,输入:object):
        '按提供时会做的方式校验一条规则，但不加进去；不检查 id 是否重复'
        来源=准入规则工具.规范化来源(输入)
        准入规则工具.检查来源标识(来源,False)
        自身.校验(来源)

    @重载运算符('[]')
    def 获取(自身,标识:str)->准入规则|None:
        '按标识取一条规则；没有就是 None'
        return 自身.已提供.get(标识)

    def 列出(自身)->list:
        '按准入顺序给出全部规则'
        return list(自身.已提供.values())

    def __iter__(自身)->object:
        '按准入顺序产出全部规则'
        return iter(自身.列出())
