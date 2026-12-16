'enable_official_plugin 通过校验后的名字。name 是 details 的线上字段'
from dataclasses import dataclass

__all__=['插件名']

@dataclass(frozen=True)
class 插件名:
    '去掉空白后的插件名'
    name:str
