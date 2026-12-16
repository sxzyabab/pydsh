'预期失败的基类。稳定 code 给工具结果、重试和回放路由，不靠解析消息'
__all__=['预期失败']

class 预期失败(Exception):
    '消息给人看，code 给机器路由。子类的 name 是构造它的类名'

    def __init__(自身,消息,错误码,原因=None):
        '原因链到 __cause__。code 与 name 是记录进工具结果的字段'
        super().__init__(消息)
        自身.code=错误码
        自身.message=消息
        自身.name=type(自身).__name__
        if isinstance(原因,BaseException):
            自身.__cause__=原因
