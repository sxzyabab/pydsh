'根智能体上的持久提醒。到点后把提醒写回原来的会话'
from dataclasses import dataclass
from functools import partial as 绑定参数
from . import 运行时,领域,异常
from .运行时 import 日程运行时
from .异常 import (
    日程日志错误,日程输入错误,日程规则非法,日程提示非法,日程时区非法,
    日程不在未来,日程时间越界,日程子体拒绝,日程持久错误,
)
from .领域 import 最短固定间隔秒,标题上限,日程视图

依赖:list=['agents','sessions','sessionPersistence']

@dataclass
class 正在看管:
    '一个根智能体、它的日程运行时，以及卸下时调用的拆除器'
    智能体:object
    运行时:日程运行时
    拆除器:object|None=None

class 日程看管:
    '这一次插件加载里，正在看的根智能体'
    def __init__(自身,上下文:object)->None:
        '记下上下文。名单为空，还没有进入停止'
        自身.上下文=上下文
        自身.名单:list[正在看管]=[]
        自身.停止中=False

    def 开始看管(自身)->object:
        '有新智能体就挂上。返回的函数在插件卸下时全部卸掉'
        取消创建监听=自身.上下文.监听('agent/created',自身.智能体已创建)
        def 停止看管()->None:
            自身.停止中=True
            取消创建监听()
            拆除器列表=[看管项.拆除器 for 看管项 in 自身.名单]
            自身.名单.clear()
            for 拆除 in 拆除器列表:
                try:
                    拆除()
                except Exception as 错误:
                    自身.上下文.日志.警告(f'日程: 拆除所有者失败: {错误}')
        return 停止看管

    def 智能体已创建(自身,派发对象,载荷:dict,*多出来的参数:object)->None:
        '新建的根智能体才挂上日程。已经在看，或正在停止，就跳过'
        智能体=载荷['agent']
        if 自身.停止中 or any(看管项.智能体 is 智能体 for 看管项 in 自身.名单):
            return
        if 智能体 not in 自身.上下文.agents.诸根():
            return
        看管项=正在看管(智能体,日程运行时(自身.上下文,智能体),None)
        看管项.拆除器=智能体.ctx.副作用(绑定参数(自身.看管这一个,看管项),'schedule.runtime()')
        自身.名单.append(看管项)

    def 看管这一个(自身,看管项:正在看管)->object:
        '监听空闲。返回卸下这一份看管的函数'
        取消状态监听=看管项.智能体.ctx.监听('agent/status',绑定参数(自身.状态时,看管项))
        看管项.运行时.请求看一遍提醒()
        def 不再看管这一个()->None:
            取消状态监听()
            try:
                看管项.运行时.拆除()
            finally:
                自身.名单=[已有 for 已有 in 自身.名单 if 已有 is not 看管项]
        return 不再看管这一个

    def 状态时(自身,看管项:正在看管,派发对象:object,状态载荷:dict,*多出来的参数:object)->None:
        '回到空闲，并且会话里出现过日程变更，就再看一遍提醒'
        if 'status' not in 状态载荷 or 状态载荷['status']!='idle':
            return
        事件列表=看管项.智能体.session.events
        if any(isinstance(事件,dict) and 'type' in 事件 and 事件['type']=='schedule/change' for 事件 in 事件列表):
            看管项.运行时.请求看一遍提醒()

class 日程插件:
    '插件加载之后新建的根智能体，才开始看日程'
    依赖:list=依赖

    def __init__(自身,上下文:object)->None:
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身)->None:
        自身.上下文.副作用(日程看管(自身.上下文).开始看管,'schedule.lifecycle()')

default=日程插件

__all__=[
    '日程插件',
    '运行时','领域','异常',
    '最短固定间隔秒','标题上限','日程输入错误','日程日志错误','日程持久错误',
    '日程规则非法','日程提示非法','日程时区非法','日程不在未来','日程时间越界','日程子体拒绝',
    '日程视图',
]
