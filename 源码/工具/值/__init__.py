'JSON 值辅助。快照是标准库 JSON 往返的分离副本；带值弱映射以弱键查找并强保留关联值；解析数据类把字段要求写在数据类声明上'
from . import (
    json值,
    字段要求,
    弱映射,
    解析协议,
    数据类声明,
    部分参数,
)
from .json值 import 快照json值,是否json值,深相等json
from .字段要求 import 任意json,解析联合,未出现,缺席
from .弱映射 import 带值弱映射
from .解析协议 import 解析元类
from .数据类声明 import 解析数据类,字段
from .部分参数 import 部分参数,空#模块名与类名相同，后一句绑定的是类，包外按类取用

__all__=[
    '快照json值','是否json值','深相等json','带值弱映射','解析元类','部分参数','空',
    '解析数据类','字段','任意json','未出现','缺席','解析联合',
]
