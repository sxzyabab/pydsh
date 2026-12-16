'''一次已认证连接在本进程里的身份。

上游的 PeerScope 由连接服务持有；本仓单树里页面与宿主同进程，没有连接服务，
所以对等端只是一个按对象身份区分的标记，带上主体与连接信号。
'''
__all__=['对等端']


class 对等端:
    '一次已认证连接。同一个对象代表同一条连接，绑定表按对象身份记'
    __slots__=('标识','主体','交互','信号')

    def __init__(自身,标识,主体=None,交互=None,信号=None):
        '标识是这条连接对外可读的名字，主体是准入结果里的 principal'
        自身.标识=标识
        自身.主体=主体
        自身.交互=交互
        自身.信号=信号

    @property
    def 已取消(自身):
        '连接信号已经取消。没有信号表示寿命由调用方持有'
        return getattr(自身.信号,'aborted',False) is True

    @property
    def 是所有者(自身):
        '主体是所有者或没有主体'
        if not isinstance(自身.主体,dict):
            return True
        return 自身.主体.get('kind') in (None,'owner')
