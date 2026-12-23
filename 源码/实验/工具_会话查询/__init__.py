'面向模型、且经工作区授权的会话历史检索与读取工具'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ...依赖.cordis import 上下文
from ...依赖.schemastery import 整数字段
from ...内核.工具 import 工具定义工具
from ...工具.超时 import 定时器延迟上限毫秒
from .入参 import 会话搜索参数,事件搜索参数,目标会话参数
from . import (
    入参,
    工作区访问,
    服务边界,
    操作,
    呈现,
)
from .操作 import 执行会话搜索,执行事件搜索,执行会话谱系,执行事件追踪,执行事件读取
from .呈现 import (
    呈现会话搜索调用,
    呈现事件搜索调用,
    呈现会话谱系调用,
    呈现事件目标调用,
)

包名='@deepseek-ai/dsh-tool-session-query'

默认最大搜索结果数=100
默认搜索超时毫秒=30000

配置={
    'maxSearchResults':整数字段(默认值=默认最大搜索结果数),
    'searchTimeoutMs':整数字段(默认值=默认搜索超时毫秒),
}

提示词文本=(
    '用 session_search 查找先前会话里的相关工作，或用 session_event_search 搜索一个会话里更早的'
    '事件。搜索结果没有游标，范围是工作区。需要谱系、关系或精确数据时，顺着有用的命中继续用 '
    'session_trace、session_event_trace 或 session_event_read。'
)

序号参数={'type':'integer','required':True,'description':'目标事件序号。'}#两个事件工具共用

def 渲染文本输出(参数:object,输出文本:str)->list:
    '字符串工具输出'
    return [{'type':'text','text':输出文本}]

文本输出={'schema':{'type':'string'},'render':渲染文本输出}

__all__=['包名','工具_会话查询插件','配置','默认最大搜索结果数','默认搜索超时毫秒']

@数据类(frozen=True)
class 会话查询配置:
    '校验后的会话查询工具部署上限'
    最大搜索结果数:int
    搜索超时毫秒:int

def 解析配置(配置值:dict)->会话查询配置:
    '解析运行时配置'
    最大结果数=配置值['maxSearchResults'] if 'maxSearchResults' in 配置值 else 默认最大搜索结果数
    超时毫秒=配置值['searchTimeoutMs'] if 'searchTimeoutMs' in 配置值 else 默认搜索超时毫秒
    if isinstance(最大结果数,bool) or (not isinstance(最大结果数,int)) or 最大结果数<1:
        raise TypeError('tool-session-query：maxSearchResults 必须是正整数')
    if isinstance(超时毫秒,bool) or (not isinstance(超时毫秒,int)) or 超时毫秒<1 or 超时毫秒>定时器延迟上限毫秒:
        raise TypeError('tool-session-query：searchTimeoutMs 必须是不大于 '+str(定时器延迟上限毫秒)+' 的正整数')
    return 会话查询配置(最大结果数,超时毫秒)

def 并发安全()->bool:
    '只读工具并发安全'
    return True

class 工具_会话查询插件:
    '登记全部五个工具及其共享的模型指引'
    依赖=['tools','systemPrompt','sessionQuery']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记五个工具，并挂上共享的模型指引'
        #解析部署上限，写入系统提示词
        上下文=自身.上下文
        配置值=自身.配置值
        部署配置=解析配置(配置值)
        上下文.systemPrompt.段落({'name':'tool:session-query','order':113,'text':提示词文本})
        #执行走本包操作，呈现只出卡片
        def 执行搜索会话(参数:dict,执行:object)->str:
            'session_search'
            return 执行会话搜索(上下文,参数,执行,部署配置.最大搜索结果数)
        def 执行搜索事件(参数:dict,执行:object)->str:
            'session_event_search'
            return 执行事件搜索(上下文,参数,执行,部署配置.最大搜索结果数)
        def 执行谱系(参数:dict,执行:object)->str:
            'session_trace'
            return 执行会话谱系(上下文,参数,执行)
        def 执行追踪(参数:dict,执行:object)->str:
            'session_event_trace'
            return 执行事件追踪(上下文,参数,执行)
        def 呈现追踪(参数:dict)->dict:
            '追踪卡'
            return 呈现事件目标调用('追踪事件',参数)
        def 执行读取(参数:dict,执行:object)->str:
            'session_event_read'
            return 执行事件读取(上下文,参数,执行)
        def 呈现读取(参数:dict)->dict:
            '读取卡'
            return 呈现事件目标调用('读取事件',参数)
        #按搜索、事件搜索、谱系、追踪、读取登记
        上下文.tools.register(工具定义工具.定义工具({
            'name':'session_search','description':'在调用方工作区里搜索先前的会话，并返回每个会话里最强的匹配事件。',
            'parameters':会话搜索参数,'output':文本输出,'timeoutMs':部署配置.搜索超时毫秒,
            'execute':执行搜索会话,
            'presentCall':呈现会话搜索调用,
        }))
        上下文.tools.register(工具定义工具.定义工具({
            'name':'session_event_search','description':'在一个已授权会话里搜索先前的事件；当前会话会排除正在执行这次调用的步骤。',
            'parameters':事件搜索参数,'output':文本输出,'timeoutMs':部署配置.搜索超时毫秒,
            'execute':执行搜索事件,
            'presentCall':呈现事件搜索调用,
        }))
        上下文.tools.register(工具定义工具.定义工具({
            'name':'session_trace','description':'读取一个会话周围已授权的会话谱系，包括完整的、可见的祖先和后代关系。',
            'parameters':目标会话参数,'output':文本输出,'isConcurrencySafe':并发安全,
            'execute':执行谱系,
            'presentCall':呈现会话谱系调用,
        }))
        上下文.tools.register(工具定义工具.定义工具({
            'name':'session_event_trace','description':'读取已授权会话中一个事件的每一次直接替换，以及它与被引用源事件的关系。',
            'parameters':{**目标会话参数,'seq':序号参数},
            'output':文本输出,'isConcurrencySafe':并发安全,
            'execute':执行追踪,
            'presentCall':呈现追踪,
        }))
        上下文.tools.register(工具定义工具.定义工具({
            'name':'session_event_read','description':'从已授权会话读取一个完整、未经删节的事件，以及可选的相邻原始事件摘要。',
            'parameters':{
                **目标会话参数,
                'seq':序号参数,
                'before':{'type':'integer','description':'要摘要的前序原始事件数量。省略表示不要。'},
                'after':{'type':'integer','description':'要摘要的后续原始事件数量。省略表示不要。'},
            },'output':文本输出,'isConcurrencySafe':并发安全,
            'execute':执行读取,
            'presentCall':呈现读取,
        }))

default=工具_会话查询插件
