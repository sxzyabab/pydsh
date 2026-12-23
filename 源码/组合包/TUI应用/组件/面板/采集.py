'''面板数据。面板只吃这些只读结构，自己不取服务、不读盘'''
from __future__ import annotations
from dataclasses import dataclass as 数据类
from .....工具.值 import 解析数据类,字段,任意json
from ...异常 import TUI应用错误
from ...模型.转录 import 用量

__all__=['文件条目','文件数据','任务行','任务数据','子智能体行','子智能体数据',
    '计划数据','阻塞说明','目标视图','目标数据','统计数据','轨迹事件','轨迹数据',
    '变更行','变更数据','面板数据']

@数据类(frozen=True)
class 文件条目:
    '目录里的一个条目'
    名称:str
    是目录:bool
    路径:str

@数据类(frozen=True)
class 文件数据:
    '路径、条目、预览与选中位。没有预览时预览为 None'
    路径:str
    条目:tuple
    预览:tuple|None
    选中:int

@数据类(frozen=True)
class 任务行:
    '后台任务的一行'
    标识:str
    标签:str
    状态:str

@数据类(frozen=True)
class 任务数据:
    '任务行与选中位'
    任务行:tuple
    选中:int

@数据类(frozen=True)
class 子智能体行:
    '子智能体后代树的一行；诊断行只有种类、标识与原因'
    深度:int
    种类:str
    标识:str
    标签:str
    模式:str
    活动:str
    原因:str

@数据类(frozen=True)
class 子智能体数据:
    '子智能体行与选中位'
    子智能体行:tuple
    选中:int

@解析数据类(错误=TUI应用错误)
class 计划数据:
    '计划模式状态与正文。待决为 None 表示服务没给出未决选择'
    有服务:bool
    激活:bool
    待决:bool|None
    正文:str

    @classmethod
    def 从读数(类,读数:object)->计划数据:
        '按计划服务交回的读数组装。没有未决选择时待决为 None'
        待决=读数.未决激活 if 读数.带未决 else None
        return 类.解析({
            '有服务':True,'激活':读数.激活,'待决':待决,'正文':'',})

@解析数据类(错误=TUI应用错误)
class 阻塞说明:
    '目标的阻塞说明；码给机器路由，说明给人看'
    码:str=字段(键名='code')
    说明:str=字段(键名='message')

    @classmethod
    def 从原始(类,原始:dict|None)->阻塞说明|None:
        '从目标服务交来的 blockedReason 取值；缺席交回 None'
        if 原始 is None:
            return None
        return 类.解析({'code':原始['code'],'message':原始['message']})

@解析数据类(错误=TUI应用错误)
class 目标视图:
    '目标服务交来的当前目标。阻塞原因只在阻塞阶段出现'
    阶段:str=字段(键名='phase')
    已启轮次:任意json=字段(键名='roundsStarted')
    轮次上限:任意json=字段(键名='maxGoalRounds')
    陈述:str=字段(键名='objective')
    阻塞原因:阻塞说明|None=字段(键名='blockedReason',默认值=None)

    @classmethod
    def 从原始(类,原始:dict|None)->目标视图|None:
        '从目标服务的视图取值；没有当前目标交回 None'
        if 原始 is None:
            return None
        阶段=原始['phase']
        已启轮次=原始['roundsStarted']
        轮次上限=原始['maxGoalRounds']
        陈述=原始['objective']
        阻塞原文=原始['blockedReason'] if 'blockedReason' in 原始 else None
        有效={
            'phase':阶段,'roundsStarted':已启轮次,
            'maxGoalRounds':轮次上限,'objective':陈述,}
        if 阻塞原文 is not None:
            有效['blockedReason']={
                'code':阻塞原文['code'],
                'message':阻塞原文['message'],}
        return 类.解析(有效)

@数据类(frozen=True)
class 目标数据:
    '目标视图；没有服务或没有目标时视图为空'
    有服务:bool
    视图:目标视图|None

@数据类(frozen=True)
class 统计数据:
    '上下文总量、表面令牌与模型容量'
    有服务:bool
    总量:int
    表面:int
    容量:int|None
    用量:用量|None
    事件数:int

@数据类(frozen=True)
class 轨迹事件:
    '事件表的一行'
    序号:object
    类型:str

@数据类(frozen=True)
class 轨迹数据:
    '事件序号与类型，加一个滚动偏移'
    事件:tuple
    偏移:int

@数据类(frozen=True)
class 变更行:
    '一次写类工具调用'
    名字:str
    摘要:str
    状态:str

@数据类(frozen=True)
class 变更数据:
    '写类工具行与选中位'
    变更行:tuple
    选中:int

@数据类(frozen=True)
class 面板数据:
    '一帧右栏八个面板各自的只读数据'
    文件:文件数据
    任务:任务数据
    子智能体:子智能体数据
    计划:计划数据
    目标:目标数据
    统计:统计数据
    轨迹:轨迹数据
    变更:变更数据

    def 按页(自身,页号:int)->文件数据|任务数据|子智能体数据|计划数据|目标数据|统计数据|轨迹数据|变更数据:
        '按面板顺序取那一页的数据；顺序与面板类表一致，调用方保证页号合法'
        页=(自身.文件,自身.任务,自身.子智能体,自身.计划,
            自身.目标,自身.统计,自身.轨迹,自身.变更)
        return 页[页号]
