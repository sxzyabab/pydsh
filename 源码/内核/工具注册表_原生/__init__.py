'''原生执行器把一批模型调用翻成唯一派发车道的输入，并按原序写 tool/call 与 tool/result。

可见工具直接调用，不另建派发池。
'''
import json
from dataclasses import dataclass as 数据类
from ...模型后端.llm import 创建工具结果消息
from ..工具 import 解析并行上限,派发车道
__all__=(
    '原生工具执行器','执行工具批次','批次执行错误','工具注册表_原生插件',
)

class 批次执行错误(Exception):
    '整批内部失败；只认已经提交的结果'
    def __init__(自身,原因,部分):
        '保留原因和已提交的部分结果'
        super().__init__('原生工具执行器：整批执行失败，原因：'+str(原因))
        自身.name='ToolBatchExecutionError'
        自身.cause=原因
        自身.__cause__=原因
        自身.部分=部分

@数据类(frozen=True)
class 批次结果项:
    '一条已提交调用的调用号与线值'
    调用号:object
    线值:object

class 批次记录:
    '把一批模型调用按顺序写进会话，并收集结果'
    def __init__(自身,智能体,日志):
        '记下写谁与写在哪一步'
        自身.智能体=智能体
        自身.日志=日志
        自身.结果表=[]
        自身.上下文表=[]
        自身.已结束=False
        自身.调用序号={}#callId → tool/call 序号

    def 开始(自身,调用块):
        '追加 tool/call，记下结果要引用的序号'
        if 自身.日志 is None:
            return
        事件=自身.智能体.session.追加('tool/call',{
            'turn':自身.日志['turn'],
            'step':自身.日志['step'],
            'callId':调用块['id'],
            'name':调用块['name'],
            'arguments':调用块['arguments'] if 'arguments' in 调用块 else '',
        })
        自身.调用序号[调用块['id']]=事件['seq']

    def 提交(自身,调用块,线值):
        '追加 tool/result，收下结果并记下是否结束本轮'
        if 自身.日志 is not None:
            载荷={
                'turn':自身.日志['turn'],
                'step':自身.日志['step'],
                'message':创建工具结果消息({
                    'callId':调用块['id'],
                    'content':线值['content'],
                    'isError':线值['isError'],
                }),
            }
            错误=线值['error'] if 'error' in 线值 else None
            信息=错误['info'] if isinstance(错误,dict) and 'info' in 错误 else None
            if 信息 is not None:
                载荷['error']=信息#结构化错误身份
            if 线值.get('meta') is not None:
                载荷['meta']=线值['meta']#呈现元数据
            自身.智能体.session.追加('tool/result',载荷,{'surfaceOp':'append','sourceEventSeqs':[自身.调用序号[调用块['id']]]})
        自身.结果表.append(批次结果项(调用块['id'],线值))
        自身.上下文表.extend(线值['additionalContexts'] if 'additionalContexts' in 线值 else [])
        if 线值.get('concludesTurn') is True:
            自身.已结束=True

    def 结果(自身):
        '交出已提交的批次结果'
        return {
            'results':[{'callId':项.调用号,'result':项.线值} for 项 in 自身.结果表],
            'additionalContexts':list(自身.上下文表),
            'concluded':自身.已结束,
        }

def 解析参数(原始):
    '非法 JSON 保持原文，空输入变成空对象'
    if 原始 is None or 原始=='':
        return {}
    if not isinstance(原始,str):
        return 原始
    try:
        return json.loads(原始)
    except (json.JSONDecodeError,ValueError):
        return 原始

def 执行工具批次(输入,工具,默认上限):
    '跑完一批工具调用。显式上限优先，写入次序由车道保住'
    # 先收下智能体、日志和本批上限
    智能体=输入['agent'] if 'agent' in 输入 else None
    记录=批次记录(智能体,输入['log'] if 'log' in 输入 else None)
    显式上限=输入['maxParallelToolCalls'] if 'maxParallelToolCalls' in 输入 else None
    上限=默认上限 if 显式上限 is None else 解析并行上限(显式上限)
    工具集=输入['toolSet'] if 'toolSet' in 输入 else None
    调用块表={调用块['id']:调用块 for 调用块 in 输入['calls']}

    def 开始回调(执行输入):
        '写 tool/call'
        记录.开始(调用块表[执行输入['callId']])

    def 完成回调(执行输入,线值):
        '写 tool/result'
        记录.提交(调用块表[执行输入['callId']],线值)

    # 按模型给出的顺序交件，再按同样顺序取结果
    车道=派发车道(工具,上限,开始回调,完成回调)
    结局表=[]
    with 车道:
        try:
            for 调用块 in 输入['calls']:
                执行输入={'callId':调用块['id'],'name':调用块['name'],'arguments':解析参数(调用块['arguments'] if 'arguments' in 调用块 else None)}
                if 智能体 is not None:
                    执行输入['agent']=智能体
                if 工具集 is not None:
                    执行输入['toolSet']=工具集#管线目前不读
                结局表.append(车道.交件(执行输入,工具.执行模式(执行输入)))
            for 结局 in 结局表:
                结局.result()#顺序等，先失败的先抛
        except Exception as 错误:
            raise 批次执行错误(错误,记录.结果()) from 错误#带上已提交部分
    return 记录.结果()

class 原生工具执行器:
    '直接执行可见能力，并负责整批结算'
    def __init__(自身,上下文,最大并行=None):
        '记下上下文与并行上限；上限缺省沿用工具服务的默认值'
        自身.上下文=上下文
        自身.最大并行=解析并行上限(最大并行) if 最大并行 is not None else 解析并行上限(None)
        自身.段落表=()#原生执行器没有自己的提示词段

    def 描述(自身,工具列表):
        '把可见定义投影成模型模式，不脱离参数'
        return {'schemas':[自身.上下文.tools.投影模式(定义,False) for 定义 in 工具列表]}

    def 执行(自身,输入):
        '把整批交给唯一的派发车道'
        return 执行工具批次(输入,自身.上下文.tools,自身.最大并行)

class 工具注册表_原生插件:
    '在挂载作用域选择原生执行'
    依赖=['tools']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '把原生执行器交给 tools'
        自身.上下文.tools.设置执行器(原生工具执行器(自身.上下文))

default=工具注册表_原生插件
