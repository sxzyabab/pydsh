'工作流缝上引擎消费和产出的数据。事件名仍是线上字面量'
from dataclasses import dataclass as 数据类

@数据类(frozen=True)
class 工作流阶段:
    '进度分组。不决定脚本怎么执行'
    标题:str
    细节:str=None
    提供方:str=None
    模型:str=None

@数据类(frozen=True)
class 工作流元数据:
    '脚本身份。名称和描述必填，其余是注解'
    名称:str
    描述:str
    适用:str=None
    阶段:tuple=None

@数据类(frozen=True)
class 工作流结果:
    '一次运行的结局。值只在 completed 时有意义'
    结果值:object
    停止原因:str
    已启动智能体数:int
    错误:str=None

@数据类(frozen=True)
class 工作流运行身份:
    '每条 workflow 事件携带的身份。不是存活的运行本身'
    标识:str
    元数据:工作流元数据

@数据类(frozen=True)
class 工作流智能体信息:
    '一次 agent() 调用的身份'
    序号:int
    标签:str
    子标识:str
    阶段:str=None

@数据类(frozen=True)
class 工作流智能体结束信息:
    '一次 agent() 调用的结算'
    序号:int
    标签:str
    子标识:str
    结局:str
    阶段:str=None

@数据类(frozen=True)
class 工作流结果信息:
    '结束事件里的结局。故意不带脚本返回值'
    停止原因:str
    已启动智能体数:int
    错误:str=None

__all__=[
    '工作流阶段','工作流元数据','工作流结果','工作流运行身份',
    '工作流智能体信息','工作流智能体结束信息','工作流结果信息',
]
