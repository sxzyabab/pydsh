'共用的事件语义文档投影'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .抽取 import 事件文本抽取
lazy from ..观测.追踪 import 日志分析

__all__=['搜索文档构建工具']


@数据类(frozen=True)
class 搜索文档:
    '一条可检索的事件语义文档。type 是事件类型'
    会话号:str
    序号:int
    类型:str
    时间:object
    表面:str
    文本:str

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        return {
            'sessionId':自身.会话号,'seq':自身.序号,'type':自身.类型,
            'time':自身.时间,'surface':自身.表面,'text':自身.文本,
        }


class 搜索文档构建工具:
    '为完整原始日志构建第一方语义文档'

    @staticmethod
    def 构建(会话号:str,事件列表:tuple|list)->list:
        '结构事件没有可检索文本，不进文档'
        分析=日志分析.分析(会话号,事件列表)
        文档列表=[]
        for 事件,记录 in zip(事件列表,分析.记录):
            文本=事件文本抽取.抽取(事件)
            if len(文本)==0:
                continue
            文档列表.append(搜索文档(会话号,记录.序号,记录.类型,记录.时间,记录.表面,文本))
        return 文档列表
