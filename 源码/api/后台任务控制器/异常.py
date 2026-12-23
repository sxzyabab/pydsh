'后台任务控制器的失败。job/not-found 表示这一会话的名册里没有可终止的行'
from __future__ import annotations
__all__=['后台任务错误']

class 后台任务错误(Exception):
    '作业控制失败。附加信息做成属性'
    def __init__(自身,错误码:str,消息:str,详情:dict|None=None,原因:BaseException|None=None):
        '原因链只留本进程'
        super().__init__(消息)
        自身.code=错误码
        自身.message=消息
        自身.details={} if 详情 is None else 详情#缺省空对象
        if 原因 is not None:
            自身.__cause__=原因
