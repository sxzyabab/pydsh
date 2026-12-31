'一个作用域的完整工具注册表贡献，以及它持有的一条已编译限制'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..作用域 import 匿名条目,具名条目
lazy from .异常 import 工具错误

__all__=['工具限制','工具层']

@数据类(frozen=True)
class 工具限制:
    '一条已编译的继承工具过滤。名单缺席表示这一侧不设限'
    白名单:frozenset=None
    黑名单:frozenset=None

    def 接纳(自身,工具名文本:str)->bool:
        '这条限制是否放行一个继承工具名'
        if 自身.白名单 is not None and 工具名文本 not in 自身.白名单:
            return False
        if 自身.黑名单 is not None and 工具名文本 in 自身.黑名单:
            return False
        return True

class 工具层:
    '一个作用域的完整工具注册表贡献'
    def __init__(自身,作用域:object):
        '按作用域建层'
        自身.作用域=作用域#本层所属作用域，限制校验靠它区分自有与继承
        def 重复错误(工具名文本:str)->工具错误:
            '重复注册诊断'
            if 作用域 is None:
                return 工具错误('工具 "'+工具名文本+'" 已登记（若要按智能体变体，请经该智能体的 `agent.ctx` 登记）')
            return 工具错误('工具 "'+工具名文本+'" 已在本作用域登记')
        自身.工具=具名条目(重复错误)
        自身.限制=匿名条目()
        自身.守卫=匿名条目()
        自身.模式=None

    def __bool__(自身)->bool:
        '本层是否还有贡献'
        return bool(自身.工具) or bool(自身.限制) or bool(自身.守卫) or 自身.模式 is not None

    def 接纳(自身,工具名文本:str)->bool:
        '本层每条已编译限制是否都接纳一个全局工具名'
        for 限制 in 自身.限制:
            if not 限制.接纳(工具名文本):
                return False
        return True
