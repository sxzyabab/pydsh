'向 web 注册匿名公开 HTTP(S) 抓取提供方'
from ...依赖.schemastery import 字符串字段,数字字段
from ...基础设施.通用工具 import 是否正有限数,是否整值数
from ...工具.超时 import 定时器延迟上限毫秒
from .提供方 import HTTP抓取提供方

__all__=['包名','web抓取_http插件','配置模式']

默认用户代理='deepseek-harness/0.0.1 (+https://github.com/deepseek-ai)'#产品代理，不是浏览器伪装

包名='@deepseek-ai/dsh-web-fetch-http'
配置模式={
    'maxUrlLength':数字字段(默认值=2048),
    'maxResponseBytes':数字字段(默认值=5000000),
    'maxBodyChars':数字字段(默认值=100000),
    'timeoutMs':数字字段(默认值=30000),#须落在定时器能表示的延迟内
    'maxRedirects':数字字段(默认值=5),
    'userAgent':字符串字段(默认值=默认用户代理),
}

from .异常 import 抓取配置错误
from . import (
    策略,
)

def 断言正有限(名称字,输入值):
    '资源上限（字节/字符/长度/超时封顶）必须是正有限数'
    if not 是否正有限数(输入值):
        raise 抓取配置错误(f'web-fetch-http: {名称字} 必须是正的有限数')

def 断言超时毫秒(输入值):
    '超过定时器能表示的延迟就拒绝，避免被收成别的间隔'
    断言正有限('timeoutMs',输入值)
    if 输入值>定时器延迟上限毫秒:
        raise 抓取配置错误(f'web-fetch-http: timeoutMs 不能超过 {定时器延迟上限毫秒}')

def 断言非负整数(名称字,输入值):
    '重定向跳数上限必须是非负整数（0 表示不跟随重定向）'
    if not 是否整值数(输入值) or 输入值<0:
        raise 抓取配置错误(f'web-fetch-http: {名称字} 必须是非负整数')

class web抓取_http插件:
    """向 web 注册本地 HTTP(S) 抓取提供方。
    配置为 dict"""
    依赖=['web']
    Config=配置模式

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置=自身.配置值
        断言正有限('maxUrlLength',配置['maxUrlLength'])
        断言正有限('maxResponseBytes',配置['maxResponseBytes'])
        断言正有限('maxBodyChars',配置['maxBodyChars'])
        断言超时毫秒(配置['timeoutMs'])
        断言非负整数('maxRedirects',配置['maxRedirects'])
        上限={
            'maxUrlLength':配置['maxUrlLength'],
            'maxResponseBytes':配置['maxResponseBytes'],
            'maxBodyChars':配置['maxBodyChars'],
            'timeoutMs':配置['timeoutMs'],
            'maxRedirects':配置['maxRedirects'],
            'userAgent':配置['userAgent'],
        }
        上下文.web.注册抓取提供方(HTTP抓取提供方(上限))

default=web抓取_http插件
