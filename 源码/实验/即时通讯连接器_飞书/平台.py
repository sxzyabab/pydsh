'飞书平台登记：把 lark 交给连接器，附上应用登记、就绪检查与开通对话'
from __future__ import annotations
lazy from pydantic import ValidationError
lazy from .异常 import 即时通讯连接器飞书协议错误
lazy from .清单 import 机器人选项

__all__=['平台标识','默认请求超时毫秒','选项模式','适配器服务名']

平台标识='lark'
默认请求超时毫秒=30000
适配器服务名='imAdapterLark'


class 选项模式:
    '飞书机器人选项'

    def 校验数据(自身,数据:object=None)->dict:
        '补默认值并校验'
        try:
            return 机器人选项.model_validate({} if 数据 is None else 数据).model_dump(by_alias=True)
        except ValidationError as 错误:
            raise 即时通讯连接器飞书协议错误(f'飞书机器人选项不合法：{错误}') from None
