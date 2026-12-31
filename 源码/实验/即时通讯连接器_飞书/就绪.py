'飞书应用对它那个连接器机器人的就绪检查：以应用自己的身份读版本与订阅，报出还缺什么'
from __future__ import annotations
lazy from .异常 import 即时通讯连接器飞书错误,即时通讯连接器飞书协议错误

__all__=['就绪请求','已发布状态','待审核状态','凭据被拒错误','缺权限错误','就绪读取工具','缺项工具']

已发布状态=1
待审核状态=3
缺权限码=99991672


class 就绪请求:
    '一次就绪检查要看的东西'

    def __init__(自身,应用标识:str,密钥:str,选项:dict,传输:object,超时毫秒:int|float):
        '应用自己的凭据，加传输与时限'
        自身.appId=应用标识
        自身.secret=密钥
        自身.options=选项
        自身.transport=传输
        自身.timeoutMs=超时毫秒


class 凭据被拒错误(即时通讯连接器飞书错误):
    '平台不认这个应用 id 或密钥'


class 缺权限错误(即时通讯连接器飞书错误):
    '应用缺少读自己配置所需的权限'
    def __init__(自身,地址:str,码:int,消息:object):
        '平台给出的数字码写进消息，调用方靠类型分流'
        super().__init__(f'{地址} 回答了 {码}：{消息 if 消息 is not None else "没有消息"}')


class 就绪读取工具:
    '带租户令牌读取飞书应用配置'
    @staticmethod
    def 读取(请求:就绪请求,地址:str,令牌:str)->dict:
        '一次带令牌的读；平台用错误码回答时按缺权限或协议错误分流'
        载荷=请求.transport.读取(地址,令牌,请求.timeoutMs)
        if not isinstance(载荷,dict):
            raise 即时通讯连接器飞书协议错误(f'{地址} 的响应不是对象')
        错误=载荷.get('code')
        if isinstance(错误,int) and 错误!=0:
            if 错误==缺权限码:
                raise 缺权限错误(地址,错误,载荷.get('msg'))
            raise 即时通讯连接器飞书协议错误(f'{地址} 回答了错误码 {错误}：{载荷.get("msg")}')
        return 载荷


class 缺项工具:
    '必需权限项与已订阅项的差集'
    @staticmethod
    def 缺项(必需:list,已有:list)->list:
        '必需项里还没有的那些'
        已有集=set(已有)
        return [项 for 项 in 必需 if 项 not in 已有集]
