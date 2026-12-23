'宿主启动一次运行时交给引擎的请求'
from dataclasses import dataclass as 数据类

@数据类(frozen=True)
class 工作流启动请求:
    '脚本、模型交来的元数据，以及这次运行所代表的父智能体'
    脚本:str
    元数据:dict
    父智能体:object
    参数:object=None
    子提供方:str=None
    最大总智能体:int=None
    信号:object=None

__all__=['工作流启动请求']
