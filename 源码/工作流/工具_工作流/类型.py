'父会话里那四条工作流记录。写进日志时才换成英文键'
from __future__ import annotations
from dataclasses import dataclass as 数据类

@数据类(frozen=True)
class 工具工作流运行开始数据:
    '打开一条持久的顶层工作流运行记录'
    运行标识:str
    名称:str

    def 转字典(自身)->dict:
        '落盘用的线路字典'
        return {'runId':自身.运行标识,'name':自身.名称}

@数据类(frozen=True)
class 工具工作流智能体开始数据:
    '子会话发布后记下一名成员'
    运行标识:str
    序号:int
    标签:str
    子标识:str
    阶段:str=None

    def 转字典(自身)->dict:
        '落盘用的线路字典。没有阶段时省略该键'
        数据={'runId':自身.运行标识,'seq':自身.序号,'label':自身.标签,'childId':自身.子标识}
        if 自身.阶段 is not None:
            数据['phase']=自身.阶段
        return 数据

@数据类(frozen=True)
class 工具工作流智能体结束数据:
    '结算一名已经开始的成员'
    运行标识:str
    序号:int
    结局:str

    def 转字典(自身)->dict:
        '落盘用的线路字典'
        return {'runId':自身.运行标识,'seq':自身.序号,'outcome':自身.结局}

@数据类(frozen=True)
class 工具工作流运行结束数据:
    '资源停干净之后关闭这条运行'
    运行标识:str
    停止原因:str

    def 转字典(自身)->dict:
        '落盘用的线路字典'
        return {'runId':自身.运行标识,'stopReason':自身.停止原因}

__all__=[
    '工具工作流运行开始数据',
    '工具工作流智能体开始数据',
    '工具工作流智能体结束数据',
    '工具工作流运行结束数据',
]
