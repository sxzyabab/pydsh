from __future__ import annotations

class 审批错误(Exception):
    '审批结算被拒绝，或同一条已经结算过时抛出'


class 审批委托(Exception):
    '未作答的审批交给瀑布下一环时的标记。页面不显示这句话'
    def __init__(自身,标记:object):
        '记下这一次委托的身份，用来和别的失败分开'
        super().__init__('待决审批已委托给下一环')
        自身.标记=标记#这一次委托的身份
