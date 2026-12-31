'''无凭据的 YAML 取回：整份响应的时限与字节上限，失败只回报稳定分类'''
from dataclasses import dataclass as 数据类

__all__=['取回结果']

@数据类(frozen=True)
class 取回结果:
    '一次远程取回。成功时配置有值，失败时原因有值，http 失败才有状态'
    种类:str
    配置:object=None
    原因:object=None
    状态:object=None
