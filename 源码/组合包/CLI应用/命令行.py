'命令行应用的旗标解析：任务位置参数、--session-id、--json 与 --help'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['启动载荷']


@数据类(frozen=True)
class 启动载荷:
    '命令行解析出的任务、会话标识与 JSON 旗'
    任务:object
    会话标识:object
    是否json:bool

    def 成字典(自身)->dict:
        '交给运行器配置前按原键组回；缺席字段不写入'
        结果={'json':自身.是否json}
        if 自身.任务 is not None:
            结果['task']=自身.任务
        if 自身.会话标识 is not None:
            结果['sessionId']=自身.会话标识
        return 结果
