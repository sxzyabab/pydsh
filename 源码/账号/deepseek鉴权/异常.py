from __future__ import annotations
__all__=['鉴权错误','鉴权请求非法','凭证非法','重复连接','连接未解析','部署错误']

class 鉴权错误(Exception):
    'DeepSeek 鉴权失败。消息里不得含凭证明文'

class 鉴权请求非法(鉴权错误,ValueError):
    '调用方交来的请求字典缺少必填键或键的值形态不对。改请求就能过'

class 凭证非法(鉴权错误,ValueError):
    '已配置的密钥为空或含有请求头无法携带的字符。换密钥就能过'

class 重复连接(鉴权错误,RuntimeError):
    '这个凭证种类的部署已经连过'

class 连接未解析(鉴权错误):
    '连接或部署读失败，后面的候选不再继续'
    def __init__(自身,消息:str,原因:object|None=None):
        '原因挂到异常链上，消息里已经写了给人看的说明'
        super().__init__(消息)
        if 原因 is not None:
            自身.__cause__=原因
            自身.cause=原因

class 部署错误(ValueError):
    '启动环境里的部署地址无法解析，区别于已连接路由的设置失败'
    def __init__(自身,原因:object):
        '原因是变量值不是合法部署 URL 的底层失败'
        super().__init__('部署未解析')
        自身.__cause__=原因
        自身.cause=原因
