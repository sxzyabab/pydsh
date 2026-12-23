'把 harness 消息映射成 DeepSeek 的 OpenAI 兼容 messages，系统、工具和推理字段以官方文档为准。本版只做纯文本，图片块直接报不支持。'
from __future__ import annotations
import json#工具调用参数是 JSON 文本
from typing import TYPE_CHECKING as 仅类型检查
from ..llm import 语言模型错误
if 仅类型检查:
    from .配置模式 import 开放连接,目录模型条目

__all__=('消息序列化器',)

class 消息序列化器:
    '一次 chat.completions 请求的组装。历史来自调用方的线协议边界'
    def __init__(自身,选项:dict,连接:开放连接,历史:list):
        '记下请求选项、连接事实与历史，并先按 id 找到目录条目'
        自身.选项=选项
        自身.连接=连接
        自身.历史=历史
        自身.模型=自身.找目录条目()
        自身.消息列表=[]
        自身.系统段=[]

    @staticmethod
    def 不支持(类型:str):
        '无法表示的内容'
        raise 语言模型错误('DeepSeek OpenAI 兼容线路不能表示 '+类型,'UNSUPPORTED_CONTENT')

    @staticmethod
    def 文本段(块列表:list)->str:
        '把内容块里的文本块拼成一段；非文本块由调用方决定怎么处理'
        段=[]
        for 内容块 in 块列表:
            种类=内容块.get('type')
            if 种类=='text':
                文本=内容块.get('text') or ''
                if len(文本)>0:
                    段.append(文本)
            elif 种类=='image' or 种类=='file':
                消息序列化器.不支持(种类+' 内容')
        return '\n'.join(段)

    def 找目录条目(自身)->目录模型条目|None:
        '按 id 找这一代连接里的目录条目'
        for 条目 in 自身.连接.模型目录:
            if 条目.标识==自身.选项['model']:
                return 条目
        return None

    def 追加开发者轮次(自身,内容块:list):
        '开发者消息承载工具增删，OpenAI 兼容线路没有对应形态，改成一句文本告知'
        变更=[]
        for 块 in 内容块:
            种类=块.get('type')
            if 种类=='tool-addition':
                变更.append('工具 '+str(块.get('toolName'))+' 现在可用。')
            elif 种类=='tool-removal':
                变更.append('工具 '+str(块.get('toolName'))+' 已停用。')
        if len(变更)>0:
            自身.消息列表.append({'role':'user','content':'\n'.join(变更)})

    def 追加助手轮次(自身,内容块:list):
        '助手文本与工具调用转成一条 assistant 消息；两者都空时整条丢掉'
        文本=自身.文本段(内容块)
        调用=[]
        for 块 in 内容块:
            种类=块.get('type')
            if 种类=='tool-call':
                调用.append({
                    'id':块['id'],
                    'type':'function',
                    'function':{
                        'name':块['name'],
                        'arguments':块['arguments'] if isinstance(块.get('arguments'),str) else json.dumps(块.get('arguments') or {},ensure_ascii=False),
                    },
                })
            elif 种类=='text' or 种类=='reasoning':
                continue
            else:
                自身.不支持('assistant 内容 '+str(种类))
        #没有文本又没有调用时整条丢掉：OpenAI 要求 content 非空，否则历史不合法
        if len(调用)==0 and len(文本)==0:
            return
        条目={'role':'assistant','content':文本}
        if len(调用)>0:
            条目['tool_calls']=调用
        自身.消息列表.append(条目)

    def 追加历史(自身):
        '按角色把整段历史并进线路消息列表。请求自带的系统提示先入系统段'
        if 自身.选项.get('system'):
            自身.系统段.append(自身.选项['system'])
        for 消息 in 自身.历史:
            角色=消息.get('role')
            内容块=消息.get('content') or []
            if 角色=='developer':
                自身.追加开发者轮次(内容块)
                continue
            if 角色=='system':
                文本=自身.文本段(内容块)
                if len(文本)>0:
                    自身.系统段.append(文本)
                continue
            if 角色=='assistant':
                自身.追加助手轮次(内容块)
                continue
            if 角色=='tool':
                自身.消息列表.append({'role':'tool','tool_call_id':消息.get('toolCallId'),'content':自身.文本段(内容块)})
                continue
            文本=自身.文本段(内容块)
            if len(文本)>0:
                自身.消息列表.append({'role':'user','content':文本})

    def 解析力度(自身)->str:
        '力度优先取请求显式值，其次连接默认；思考关闭时只能是 off'
        默认=自身.连接.思考设置
        显式=自身.选项.get('reasoningEffort')
        if 显式 is not None:
            力度=显式
        elif 默认.推理力度 is not None:
            力度=默认.推理力度
        elif 默认.思考=='disabled':
            力度='off'
        else:
            力度='high'
        if 默认.思考=='disabled' and 力度!='off':
            raise 语言模型错误('DeepSeek OpenAI 兼容线路 thinking 关闭时不能用推理力度 '+str(力度),'UNSUPPORTED_REASONING_EFFORT')
        return 力度

    def 解析上限(自身)->int:
        '请求显式上限优先，其次目录条目，最后连接默认'
        上限=自身.选项.get('maxTokens')
        if 上限 is None and 自身.模型 is not None:
            上限=自身.模型.最大令牌
        if 上限 is None:
            上限=自身.连接.最大令牌
        return 上限

    def 组装(自身)->dict:
        '序列化一次完整请求，返回 chat.completions 的请求字典'
        自身.追加历史()
        if len(自身.系统段)>0:
            自身.消息列表.insert(0,{'role':'system','content':'\n\n'.join(自身.系统段)})
        力度=自身.解析力度()
        请求体={
            'model':自身.选项['model'],
            'messages':自身.消息列表,
            'stream':True,
            'stream_options':{'include_usage':True},
            'max_tokens':自身.解析上限(),
        }
        #thinking 不在 OpenAI 兼容请求的公开字段里，由适配器转进 extra_body
        if 力度=='off':
            请求体['thinking']={'type':'disabled'}
        else:
            请求体['thinking']={'type':'enabled'}
            请求体['reasoning_effort']=力度
        if 自身.选项.get('temperature') is not None:
            请求体['temperature']=自身.选项['temperature']
        if 自身.选项.get('stop') is not None:
            请求体['stop']=自身.选项['stop']
        工具列表=自身.选项.get('tools')
        if 工具列表 is not None and len(工具列表)>0:
            请求体['tools']=[
                {
                    'type':'function',
                    'function':{
                        'name':工具['name'],
                        'description':工具['description'],
                        'parameters':工具['parameters'],
                    },
                }
                for 工具 in 工具列表
            ]
        return 请求体
