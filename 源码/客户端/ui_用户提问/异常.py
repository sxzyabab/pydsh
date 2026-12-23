'提问卡片交回宿主的线路拒绝。页面上的字不从这里取'
from __future__ import annotations

__all__=['用户提问错误','提问已取消','提问已超时','提问已中断','提问拒绝']

class 用户提问错误(Exception):
    '调用方没有传入页面，或提问通道还不能作答、不能取消时抛出'

class 提问已取消(Exception):
    '用户取消这次提问'

class 提问已超时(Exception):
    '到点还没有回答'

class 提问已中断(Exception):
    '回答前被中止'

#宿主认的是 UserQuestionError 加这些码。进程内用上面的类型，码只在提问拒绝上出现
_线上面=(
    (提问已取消,'ASK_CANCELLED','the user cancelled ask_user_question'),
    (提问已超时,'ASK_TIMED_OUT','ask_user_question timed out before the user answered'),
    (提问已中断,'ASK_ABORTED','ask_user_question was aborted before the user answered'),
)

class 提问拒绝(Exception):
    '线路保留的提问拒绝。name 和 code 给宿主认，进程内不要拿 code 做分支'
    def __init__(自身,种类:object):
        '种类是提问已取消、提问已超时或提问已中断'
        for 类型,码,说明 in _线上面:
            if 种类 is 类型:
                super().__init__(说明)#英文原因是线路原文
                自身.name='UserQuestionError'
                自身.code=码
                return
        raise KeyError('没有登记的提问拒绝：'+getattr(种类,'__name__',repr(种类)))
