from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['现场行','配置查询','现场配置工具','默认页大小','最大页大小','_未写']

默认页大小=25
最大页大小=100
_未写=sentinel('_未写')#Config 没写时的标记，成字典时不带 native

@数据类(frozen=True)
class 现场行:
    '一条加载器配置的目录事实。Config 没写时不进字典'
    编号:object
    补丁编号:object
    名称:object
    状态:str
    配置模式:object=_未写

@数据类(frozen=True)
class 配置查询:
    'listConfigs 收进来的页参数。条目与名称没有时为空'
    条目:object
    名称:object
    偏移:int
    限额:int

class 现场配置工具:
    '现场配置目录的整数判定与目录行投影'

    @staticmethod
    def 是否整数(整数:object)->bool:
        '排除布尔的整数判定'
        if isinstance(整数,bool):
            return False
        if isinstance(整数,int):
            return True
        return isinstance(整数,float) and 整数.is_integer()

    @staticmethod
    def 目录行(现场:现场行)->dict:
        '去掉模型类，只留目录字段'
        return {'id':现场.编号,'patchId':现场.补丁编号,'name':现场.名称,'status':现场.状态}
