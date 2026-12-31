'设备描述的形状。字段名沿用上游，缺一项就整键不出现'
lazy from dataclasses import dataclass as 数据类

__all__=['可选字段','页面设备描述']

可选字段=('platform','browserName','browserVersion','osVersion','formFactor','model')#页面能同步读到的描述字段

@数据类(frozen=True)
class 页面设备描述:
    '当前页读到的设备描述。无接口表示整页没有浏览器接口'
    平台:str|None=None
    浏览器名:str|None=None
    浏览器版本:str|None=None
    系统版本:str|None=None
    形态:str|None=None
    型号:str|None=None
    无接口:bool=False
