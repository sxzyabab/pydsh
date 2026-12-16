'页面字段在包内传递。线上键是 slot、customLocation、bundleName、application、initialContent；应用是 application 状态，不是插件入口'
from dataclasses import dataclass

__all__=['页面字段']

@dataclass(frozen=True)
class 页面字段:
    '槽名必有。自定位置、包名、应用状态、初始内容没有时为空'
    槽名:str
    自定位置:str|None=None
    包名:str|None=None
    应用:str|None=None
    初始内容:str|None=None
