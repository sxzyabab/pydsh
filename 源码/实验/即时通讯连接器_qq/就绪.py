'QQ 应用对它那个连接器机器人的就绪检查：向令牌端点要一个访问令牌，平台没有读网关意向的接口，所以拿到令牌就算 ready'
from __future__ import annotations

__all__=['就绪请求','令牌地址']

令牌地址='https://bots.qq.com/app/getAppAccessToken'


class 就绪请求:
    '一次就绪检查要看的东西'

    def __init__(自身,应用标识:str,密钥:str,提交:object,超时毫秒:int|float):
        '应用自己的凭据，加提交者与时限'
        自身.appId=应用标识
        自身.secret=密钥
        自身.submit=提交
        自身.timeoutMs=超时毫秒
