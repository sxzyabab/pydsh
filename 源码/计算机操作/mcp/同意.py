'本连接智能体的同意应答：无人值守直接批准，或向 MCP 客户端征询'
from __future__ import annotations
lazy import json
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...交互.用户提问 import 用户取消提问
lazy from .异常 import 计算机操作协议错误
if 仅类型检查:
    from .服务器 import 协议服务器

__all__=['全部批准','征询答案','创建同意应答']

def 全部批准(问题列表:list)->dict|None:
    '不经人，把每道批准题答成它的批准标签。有一道不是批准题就整单不认'
    答案=[]
    for 题目 in 问题列表:
        意图=题目['intent'] if 'intent' in 题目 else None
        if 意图 is None or 意图['kind']!='approval':
            return None
        答案.append({'id':题目['id'],'selected':[意图['approve']]})
    return {'answers':答案}

def 征询答案(客户端:协议服务器,题目:dict,取消:object)->dict:
    '把一道题做成表单征询。拒绝在批准题上选拒绝标签，取消则中止这次提问'
    # 客户端不支持征询时不能无人批准，除非启动时允许
    if not 客户端.支持征询():
        raise 计算机操作协议错误(
            '连接的 MCP 客户端不支持征询，因此没人能批准这次请求。'
            +'请用 DSH_CUA_CONSENT=allow 启动，以便在没有人的情况下授予应用程序和指针访问')
    选项=题目['options'] if 'options' in 题目 else []
    标签=[]
    for 选项项 in 选项:
        标签.append(选项项['label'])
    if 'detail' not in 题目 or 题目['detail'] is None:
        消息=题目['question']
    else:
        消息=题目['question']+'\n\n'+题目['detail']
    结果=客户端.征询(消息,标签,取消)
    # 接受必须落在给出的标签上；批准题被拒绝时选拒绝标签
    动作=结果['action']
    if 动作=='accept':
        内容=结果['content'] if 'content' in 结果 else None
        决定=None
        if isinstance(内容,dict) and 'decision' in 内容:
            决定=内容['decision']
        if not isinstance(决定,str) or 决定 not in 标签:
            raise 计算机操作协议错误(
                'MCP 客户端接受了同意请求，但没有给出提供的答案之一：'
                +json.dumps(标签,ensure_ascii=False))
        return {'id':题目['id'],'selected':[决定]}
    if 动作=='decline':
        意图=题目['intent'] if 'intent' in 题目 else None
        if 意图 is not None and 意图['kind']=='approval':
            return {'id':题目['id'],'selected':[意图['reject']]}
        raise 用户取消提问('MCP 客户端拒绝了这次请求')
    if 动作=='cancel':
        raise 用户取消提问('MCP 客户端取消了这次请求')
    raise 计算机操作协议错误('未知的征询动作 '+str(动作))

def 创建同意应答(模式:str,属于:可调用,客户端:协议服务器)->可调用:
    '只回答本连接智能体的提问。别的智能体，以及 allow 下不是批准题的请求，交给下一应答器'
    def 应答(拥有方:object,请求:dict,下一:可调用)->object:
        '作用域瀑布把派发主体绑在第一个参数上。是否本连接只看请求里的智能体'
        智能体=请求['agent'] if 'agent' in 请求 else None
        if not 属于(智能体):
            return 下一()
        if 模式=='allow':
            答案=全部批准(请求['questions'])
            if 答案 is None:
                return 下一()
            return 答案
        答案列表=[]
        取消=请求['signal'] if 'signal' in 请求 else None
        for 题目 in 请求['questions']:
            答案列表.append(征询答案(客户端,题目,取消))
        return {'answers':答案列表}
    return 应答
