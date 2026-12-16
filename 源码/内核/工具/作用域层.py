'一个作用域的完整工具注册表贡献'
from ..作用域 import 匿名条目,具名条目
from .异常 import 工具错误

__all__=['工具层']

class 工具层:
    '一个作用域的完整工具注册表贡献'
    def __init__(自身,作用域):
        '按作用域建层'
        自身.作用域=作用域#本层所属作用域，限制校验靠它区分自有与继承
        def 重复错误(工具名文本):
            '重复注册诊断'
            if 作用域 is None:
                return 工具错误('工具 "'+工具名文本+'" 已登记（若要按智能体变体，请经该智能体的 `agent.ctx` 登记）')
            return 工具错误('工具 "'+工具名文本+'" 已在本作用域登记')
        自身.工具=具名条目(重复错误)
        自身.限制=匿名条目()
        自身.守卫=匿名条目()
        自身.模式=None

    def __bool__(自身):
        '本层是否还有贡献'
        return bool(自身.工具) or bool(自身.限制) or bool(自身.守卫) or 自身.模式 is not None

    def 接纳(自身,工具名文本):
        '本层每条已编译限制是否都接纳一个全局工具名'
        for 过滤器 in 自身.限制:
            白名单=过滤器.get('allow')
            黑名单=过滤器.get('deny')
            if (白名单 is not None and 工具名文本 not in 白名单) or (黑名单 is not None and 工具名文本 in 黑名单):
                return False
        return True

    def 守卫原因(自身,执行):
        '本层在线守卫注册的第一条单调拒绝'
        for 守卫 in 自身.守卫:
            原因=守卫(执行)
            if 原因 is not None:
                return 原因
        return None
