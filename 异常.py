class Harness异常(Exception):
    "SDK与运行时失败的基类异常"

class 传输层关闭错误(Harness异常):
    "运行时子进程退出或关闭标准输出时抛出"

class SDK协议错误(Harness异常):
    "运行时发送了超出SDK协议范围的数据时抛出"

class JSON_RPC错误(Harness异常):
    "运行时返回JSON-RPC错误响应时抛出"
    def __init__(self,code:int|None,message:str,data:object|None=None)->None:
        super().__init__(message)
        self.code=code
        self.message=message
        self.data=data

class cordis异常(Harness异常):
    ...

class 插件接口错误(cordis异常):
    ...


class API异常(Exception):
    ...

class API欠费(API异常):
    '该充值了'

class API请求被限流(API异常):
    ...

class 服务过载(API异常):
    'deepseek的API服务过载'

class API超时(API异常):
    ...

class 连接失败(API异常):
    ...

#
class 预期中的停止(Harness异常):
    ...