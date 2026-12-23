'''网页失败。按调用方的处置分类。

码不在这里。工具结果里的 WebError 码由网页工具从这些类型映射。
消息由抛出方写完整'''
from __future__ import annotations

class 网络错误(Exception):
    '网页失败的基类。调用方用它把网页失败与别处失败分开'
    def __init__(自身,消息:str,原因:object=None):
        '原因是传输或解析抛来的原始失败，有就挂上'
        super().__init__(消息)
        if isinstance(原因,BaseException):
            自身.__cause__=原因

class 网址非法(网络错误,ValueError):
    'URL 过长、协议不对或解析不了，改 URL 才能过'

class 网址被拒绝(网络错误,ValueError):
    'URL 带了凭证，去掉才能过'

class 内容类型不支持(网络错误,ValueError):
    '响应的类型或字符集不能当正文用'

class 响应过大(网络错误):
    '响应超过字节上限，缩小范围或放弃这次抓取'

class 抓取超时(网络错误,TimeoutError):
    '抓取在时限内没有完成'

class 重定向被拒(网络错误):
    '跳转次数超过上限，不再跟随'

class 提供方失败(网络错误,RuntimeError):
    '提供方或传输失败。消息里写了端点、状态和能做的下一步'

class 缺少凭据(网络错误):
    '这次请求没有可用的密钥或账号登录'

class 配置提供方缺失(网络错误,LookupError):
    '配置点名的提供方没有登记'

class 配置提供方不可用(网络错误):
    '配置点名的提供方已登记，但当前不可用'

class 没有提供方(网络错误,LookupError):
    '没有登记任何可用的提供方'

class 提供方歧义(网络错误,ValueError):
    '有多个可用提供方，必须显式配置一个'

class 提供方重复(网络错误):
    '这个标识的提供方已经登记过'


#子类不互相继承，顺序无关
失败码表=(
    (网址非法,'WEB_INVALID_URL'),
    (网址被拒绝,'WEB_BLOCKED_URL'),
    (内容类型不支持,'WEB_UNSUPPORTED_CONTENT_TYPE'),
    (响应过大,'WEB_FETCH_TOO_LARGE'),
    (抓取超时,'WEB_FETCH_TIMEOUT'),
    (重定向被拒,'WEB_REDIRECT_BLOCKED'),
    (提供方失败,'WEB_PROVIDER_ERROR'),
    (缺少凭据,'WEB_PROVIDER_CREDENTIAL_MISSING'),
    (配置提供方缺失,'WEB_PROVIDER_CONFIGURED_MISSING'),
    (配置提供方不可用,'WEB_PROVIDER_CONFIGURED_UNAVAILABLE'),
    (没有提供方,'WEB_PROVIDER_UNAVAILABLE'),
    (提供方歧义,'WEB_PROVIDER_AMBIGUOUS'),
    (提供方重复,'WEB_DUPLICATE_PROVIDER'),
)


def 取失败码(错误:object)->str:
    '''把网页失败映射成工具结果里的稳定码。

    未登记的类型当场 KeyError，新增失败种类必须同时决定它的线上身份'''
    for 类型,码 in 失败码表:
        if isinstance(错误,类型):
            return 码
    raise KeyError('没有登记边界码的网页失败类型：'+type(错误).__name__)
