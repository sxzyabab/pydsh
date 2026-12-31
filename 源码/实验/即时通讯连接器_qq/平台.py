'qq 平台登记：把 qq 交给连接器，附上扫码绑定、凭据检查与用户头像'
from __future__ import annotations
lazy import json
lazy from urllib.error import HTTPError,URLError
lazy from urllib.parse import quote
lazy from urllib.request import Request,urlopen
lazy from pydantic import ValidationError
lazy from .异常 import 即时通讯连接器qq错误
lazy from .绑定 import 系统等待,提交者
lazy from .选项 import 机器人选项
lazy from .就绪 import 就绪请求,令牌地址

__all__=['平台标识','适配器服务名','http提交者','等待者','默认请求超时毫秒']

平台标识='qq'
适配器服务名='imAdapterQq'
默认请求超时毫秒=30000


class http提交者(提交者):
    'JSON POST。不论 HTTP 状态都交回解码后的体'

    def __init__(自身,超时毫秒:int|float):
        '记下单次请求的时限'
        自身.超时毫秒=超时毫秒

    def 提交(自身,地址:str,数据:dict,超时毫秒:int|float|None=None)->object:
        '发一份 JSON 并解码回答'
        时限=自身.超时毫秒 if 超时毫秒 is None else 超时毫秒
        体=json.dumps(数据,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        请求=Request(地址,data=体,headers={'content-type':'application/json; charset=utf-8'},method='POST')
        try:
            响应=urlopen(请求,timeout=时限/1000.0)
            原始=响应.read()
            响应.close()
        except HTTPError as 错误:
            #平台用它自己的状态码报错，体里才是原因
            原始=错误.read()
            错误.close()
        except URLError as 错误:
            raise 即时通讯连接器qq错误(f'QQ 接口 {地址} 请求失败：{错误.reason}') from None
        try:
            return json.loads(原始.decode('utf-8','replace'))
        except (UnicodeError,ValueError):
            raise 即时通讯连接器qq错误(f'QQ 接口 {地址} 的响应不是 JSON') from None


class 等待者(系统等待):
    '系统定时器'

    def 等待(自身,毫秒:int|float):
        '在调用线程上等一段。等的是人扫码，等待期间不需要别的线程干活'
        import threading
        threading.Event().wait(毫秒/1000.0)


class 选项模式:
    'QQ 机器人选项'

    def 校验数据(自身,数据:object=None)->dict:
        '补默认值并校验'
        try:
            return 机器人选项.model_validate({} if 数据 is None else 数据).model_dump(by_alias=True)
        except ValidationError as 错误:
            raise 即时通讯连接器qq错误(f'QQ 机器人选项不合法：{错误}') from None
