'''一次已认证连接在本进程里的身份。

上游的 PeerScope 由连接服务持有；本仓单树里页面与宿主同进程，没有连接服务，
所以对等端只是一个按对象身份区分的标记，带上主体与交互方式。
'''
from __future__ import annotations
__all__=['对等端']


class 对等端:
    '一次已认证连接。同一个对象代表同一条连接，绑定表按对象身份记'
    __slots__=('标识','主体','交互','已结束')

    def __init__(自身,标识:str,主体:object=None,交互:object=None):
        '标识是这条连接对外可读的名字，主体是准入结果里的 principal'
        自身.标识=标识
        自身.主体=主体
        自身.交互=交互
        自身.已结束=False

    def 结束(自身):
        '调用方宣布这条连接不再存活'
        自身.已结束=True

    @property
    def 已取消(自身)->bool:
        '连接已经结束。寿命由调用方持有'
        return 自身.已结束 is True

    @property
    def 是所有者(自身)->bool:
        '主体是所有者或没有主体'
        if 自身.主体 is None:
            return True
        return 自身.主体.种类 in (None,'owner')
