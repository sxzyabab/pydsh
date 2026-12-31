lazy from . import (
    异常,
    调度,
)
lazy from .调度 import (
    线程调度器,线程登记项,
    允许编号,默认等待毫秒,
)
lazy from .异常 import 线程调度错误

__all__=[
    '线程调度器','线程调度错误',
]
