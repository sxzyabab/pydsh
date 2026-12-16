'''面板数据。面板只吃这些只读结构，自己不取服务、不读盘'''
from dataclasses import dataclass as 数据类

__all__=['文件数据','任务数据','子智能体数据','计划数据','目标数据','统计数据','轨迹数据','变更数据']

@数据类(frozen=True)
class 文件数据:
    '路径、条目、预览与选中位'
    路径:str
    条目:tuple
    预览:object
    选中:int

@数据类(frozen=True)
class 任务数据:
    '任务行：(id, 标签, 状态)'
    任务行:tuple
    选中:int

@数据类(frozen=True)
class 子智能体数据:
    '子智能体行：(深度, 种类, id, 标签, 模式, 活动, 原因)'
    子智能体行:tuple
    选中:int

@数据类(frozen=True)
class 计划数据:
    '计划模式状态与正文'
    有服务:bool
    激活:bool
    待决:object
    正文:str

@数据类(frozen=True)
class 目标数据:
    '目标视图；没有服务或没有目标时视图为空'
    有服务:bool
    视图:object

@数据类(frozen=True)
class 统计数据:
    '上下文总量、表面令牌与模型容量'
    有服务:bool
    总量:int
    表面:int
    容量:object
    用量:object
    事件数:int

@数据类(frozen=True)
class 轨迹数据:
    '事件序号与类型，加一个滚动偏移'
    事件:tuple
    偏移:int

@数据类(frozen=True)
class 变更数据:
    '写类工具行：(名字, 摘要, 状态)'
    变更行:tuple
    选中:int
