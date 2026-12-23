'QQ 应用对它那个连接器机器人的就绪检查：向令牌端点要一个访问令牌，平台没有读网关意向的接口，所以拿到令牌就算 ready'
from __future__ import annotations
from .异常 import 即时通讯连接器qq错误

__all__=['检查应用','就绪请求','令牌地址']

令牌地址='https://bots.qq.com/app/getAppAccessToken'


class 就绪请求:
    '一次就绪检查要看的东西'

    def __init__(自身,应用标识:str,密钥:str,提交:object,超时毫秒:int|float):
        '应用自己的凭据，加提交者与时限'
        自身.appId=应用标识
        自身.secret=密钥
        自身.submit=提交
        自身.timeoutMs=超时毫秒


def 检查应用(请求:就绪请求)->dict:
    '交回 ready、incomplete（凭据被拒）或 unknown'
    try:
        载荷=请求.submit.提交(令牌地址,{'appId':请求.appId,'clientSecret':请求.secret},请求.timeoutMs)
    except 即时通讯连接器qq错误 as 错误:
        return {'kind':'unknown','error':str(错误)}
    if not isinstance(载荷,dict):
        return {'kind':'unknown','error':f'{令牌地址} 的响应不是对象'}
    if 载荷.get('access_token'):
        return {'kind':'ready'}
    if 载荷.get('code') is None:
        return {'kind':'unknown','error':f'{令牌地址} 没有签发访问令牌'}
    原因=载荷.get('message')
    if 原因 is None:
        原因='code '+str(载荷['code'])
    return {'kind':'incomplete','issues':[{'code':'credentials','message':'应用 id 或密钥被拒绝：'+原因}]}
