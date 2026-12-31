'''原生执行器把一批模型调用翻成唯一派发车道的输入，并按原序写 tool/call 与 tool/result。

可见工具直接调用，不另建派发池。本包进程内的调用块与批次结算是 frozen 数据类，
交给四站与调用方的仍按原键字典，两个转换各只出现一次。
'''
from __future__ import annotations
lazy import json
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.值 import 解析数据类,字段,任意json
lazy from ...模型后端.llm import 消息工具
lazy from ..工具 import 工具常量工具,派发车道
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..工具 import 工具运行时

__all__=(
    '原生工具执行器','批次执行工具','批次执行错误','工具注册表_原生插件',
)

class 批次执行错误(Exception):
    '整批内部失败；只认已经提交的结果'
    def __init__(自身,原因:object,部分:批次结局):
        '保留原因和已提交的批次结算'
        super().__init__(f'原生工具执行器：整批执行失败，原因：{原因}')
        自身.name='ToolBatchExecutionError'
        自身.cause=原因
        自身.__cause__=原因
        自身.部分=部分

@解析数据类(错误=ValueError)
class 调用块:
    '模型发起的一条工具调用。参数原文是模型给的 JSON 文本，交给管线前才解析'
    标识:str=字段(键名='id')
    名称:str=字段(键名='name')
    参数原文:任意json=字段(键名='arguments',默认值='')

    @classmethod
    def 从原始(类,候选:dict)->调用块:
        '把线协议里的一条调用收成对象；arguments 缺席按空串，与追加 tool/call 时一致'
        return 类(
            候选['id'],候选['name'],
            候选['arguments'] if 'arguments' in 候选 else '',
        )

    def 解析后的参数(自身)->object:
        '本次调用交给工具运行时的参数值'
        return 调用块.解析参数(自身.参数原文)

    @staticmethod
    def 解析参数(原始:object)->object:
        '非法 JSON 保持原文，空输入变成空对象'
        if 原始 is None or 原始=='':
            return {}
        if not isinstance(原始,str):
            return 原始
        try:
            return json.loads(原始)
        except ValueError:
            return 原始

@解析数据类(错误=ValueError)
class 批次结果项:
    '一条已提交调用的调用号与线值'
    调用号:str=字段(键名='callId')
    线值:任意json=字段(键名='result')

@解析数据类(错误=ValueError)
class 批次结局:
    '一批工具调用的结算：按提交顺序的结果、汇总的附加上下文与是否结束本轮'
    结果项表:tuple[批次结果项, ...]=字段(键名='results')
    附加上下文:tuple[任意json, ...]=字段(键名='additionalContexts')
    已结束:bool=字段(键名='concluded')

class 批次记录:
    '把一批模型调用按交件顺序写进会话，并收集结果。车道线程是唯一调用方'
    def __init__(自身,智能体:object,日志:dict|None,调用块表:dict):
        '记下写谁、写在哪一步，以及调用号到调用块的映射'
        自身.智能体=智能体
        自身.日志=日志
        自身.调用块表=调用块表
        自身.结果表=[]
        自身.上下文表=[]
        自身.已结束=False
        自身.调用序号={}#callId → tool/call 序号

    def 开始(自身,执行输入:dict):
        '追加 tool/call，记下结果要引用的序号'
        if 自身.日志 is None:
            return
        本次调用=自身.调用块表[执行输入['callId']]
        事件=自身.智能体.session.追加('tool/call',{
            'turn':自身.日志['turn'],
            'step':自身.日志['step'],
            'callId':本次调用.标识,
            'name':本次调用.名称,
            'arguments':本次调用.参数原文,
        })
        自身.调用序号[本次调用.标识]=事件.序号

    def 提交(自身,执行输入:dict,线值:dict):
        '追加 tool/result，收下结果并记下是否结束本轮'
        本次调用=自身.调用块表[执行输入['callId']]
        if 自身.日志 is not None:
            载荷={
                'turn':自身.日志['turn'],
                'step':自身.日志['step'],
                'message':消息工具.创建工具结果消息({
                    'callId':本次调用.标识,
                    'content':线值['content'],
                    'isError':线值['isError'],
                }),
            }
            错误=线值['error'] if 'error' in 线值 else None
            信息=错误['info'] if isinstance(错误,dict) and 'info' in 错误 else None
            if 信息 is not None:
                载荷['error']=信息#结构化错误身份
            if 'meta' in 线值 and 线值['meta'] is not None:
                载荷['meta']=线值['meta']#呈现元数据
            本次序号=自身.调用序号[本次调用.标识]
            表面意图={'surfaceOp':'append','sourceEventSeqs':[本次序号]}
            自身.智能体.session.追加('tool/result',载荷,表面意图)
        自身.结果表.append(批次结果项(本次调用.标识,线值))
        附加=线值['additionalContexts'] if 'additionalContexts' in 线值 else []
        自身.上下文表.extend(附加)
        if 'concludesTurn' in 线值 and 线值['concludesTurn'] is True:
            自身.已结束=True

    def 结算(自身)->批次结局:
        '交出已提交的批次结局，集合按 tuple'
        return 批次结局(tuple(自身.结果表),tuple(自身.上下文表),自身.已结束)

class 批次执行工具:
    '把一批模型调用交给唯一派发车道，并按交件顺序结算'
    @staticmethod
    def 执行(输入:dict,工具:工具运行时,默认上限:int)->dict:
        '跑完一批工具调用。显式上限优先，写入次序由车道保住'
        # 先收下智能体、日志、本批上限与调用块
        智能体=输入['agent'] if 'agent' in 输入 else None
        显式上限=None
        if 'maxParallelToolCalls' in 输入:
            显式上限=输入['maxParallelToolCalls']
        上限=默认上限 if 显式上限 is None else 工具常量工具.解析并行上限(显式上限)
        工具集=输入['toolSet'] if 'toolSet' in 输入 else None
        调用块列表=tuple(调用块.从原始(候选) for 候选 in 输入['calls'])
        记录=批次记录(
            智能体,输入['log'] if 'log' in 输入 else None,
            {调用项.标识:调用项 for 调用项 in 调用块列表},
        )

        # 按模型给出的顺序交件，再按同样顺序取结果
        车道=派发车道(工具,上限,记录.开始,记录.提交)
        结局表=[]
        with 车道:
            try:
                for 调用项 in 调用块列表:
                    执行输入={'callId':调用项.标识,'name':调用项.名称}
                    执行输入['arguments']=调用项.解析后的参数()
                    if 智能体 is not None:
                        执行输入['agent']=智能体
                    if 工具集 is not None:
                        执行输入['toolSet']=工具集#管线目前不读
                    结局表.append(车道.交件(执行输入,工具.执行模式(执行输入)))
                for 待等结局 in 结局表:
                    待等结局.result()#顺序等，先失败的先抛
            except Exception as 错误:
                raise 批次执行错误(错误,记录.结算()) from 错误#带上已提交部分
        return 记录.结算().转字典()

class 原生工具执行器:
    '直接执行可见能力，并负责整批结算'
    def __init__(自身,上下文:上下文,最大并行:int|None=None):
        '记下上下文与并行上限；上限缺省沿用工具服务的默认值'
        自身.上下文=上下文
        自身.最大并行=工具常量工具.解析并行上限(最大并行)
        自身.段落表=()#原生执行器没有自己的提示词段

    def 描述(自身,工具列表:list)->dict:
        '把可见定义投影成模型模式，不脱离参数'
        return {'schemas':[自身.上下文.tools.投影模式(定义,False) for 定义 in 工具列表]}

    def 执行(自身,输入:dict)->dict:
        '把整批交给唯一的派发车道'
        return 批次执行工具.执行(输入,自身.上下文.tools,自身.最大并行)

class 工具注册表_原生插件:
    '在挂载作用域选择原生执行'
    依赖=['tools']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '把原生执行器交给 tools'
        自身.上下文.tools.设置执行器(原生工具执行器(自身.上下文))

default=工具注册表_原生插件
