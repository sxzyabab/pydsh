'飞书连接器的 HTTP 传输：表单与 JSON 的 POST、带租户令牌的 GET，每一路都交出解码后的 JSON 体，不管 HTTP 状态'
from __future__ import annotations
lazy import json
lazy from urllib.error import HTTPError,URLError
lazy from urllib.parse import urlencode
lazy from urllib.request import Request,urlopen
lazy from .异常 import 即时通讯连接器飞书协议错误

__all__=['http传输','传输协议']


class 传输协议:
    '连接器发出的平台请求'

    def 提交(自身,地址:str,数据:object,超时毫秒:int|float)->object:
        'POST 一份表单或 JSON；交回解码后的 JSON 体'
        raise NotImplementedError('传输协议.提交')

    def 读取(自身,地址:str,令牌:str,超时毫秒:int|float)->object:
        '带租户访问令牌 GET；交回解码后的 JSON 体'
        raise NotImplementedError('传输协议.读取')


class http传输(传输协议):
    '每一个 HTTP 状态都是一次回答，成没成由响应体说'

    def __init__(自身,超时毫秒:int|float):
        '记下单次请求的时限'
        自身.超时毫秒=超时毫秒

    def 提交(自身,地址:str,数据:object,超时毫秒:int|float|None=None)->object:
        '表单体按 x-www-form-urlencoded 发，对象体按 JSON 发'
        时限=自身.超时毫秒 if 超时毫秒 is None else 超时毫秒
        if isinstance(数据,dict):
            体=json.dumps(数据,ensure_ascii=False,separators=(',',':')).encode('utf-8')
            请求头={'content-type':'application/json; charset=utf-8'}
        else:
            体=urlencode(list(数据)).encode('utf-8')
            请求头={'content-type':'application/x-www-form-urlencoded; charset=utf-8'}
        return 自身.发(地址,体,请求头,时限)

    def 读取(自身,地址:str,令牌:str,超时毫秒:int|float|None=None)->object:
        '带 Bearer 令牌的 GET'
        时限=自身.超时毫秒 if 超时毫秒 is None else 超时毫秒
        return 自身.发(地址,None,{'authorization':'Bearer '+令牌},时限)

    def 发(自身,地址:str,体:bytes|None,请求头:dict,超时毫秒:int|float)->object:
        '发一次请求并解码 JSON 体。传输失败或体不是 JSON 才抛'
        请求=Request(地址,data=体,headers=请求头,method='POST' if 体 is not None else 'GET')
        try:
            响应=urlopen(请求,timeout=超时毫秒/1000.0)
            原始=响应.read()
            响应.close()
        except HTTPError as 错误:
            #协议用它自己的状态码报错，体里才是原因
            原始=错误.read()
            错误.close()
        except URLError as 错误:
            raise 即时通讯连接器飞书协议错误(f'飞书接口 {地址} 请求失败：{错误.reason}') from None
        try:
            return json.loads(原始.decode('utf-8','replace'))
        except (UnicodeError,ValueError):
            raise 即时通讯连接器飞书协议错误(f'飞书接口 {地址} 的响应不是 JSON') from None
