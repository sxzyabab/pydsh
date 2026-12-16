'把 harness 消息映射成 DeepSeek 的 OpenAI 兼容 messages，系统、工具和推理字段以官方文档为准。本版只做纯文本，图片块直接报不支持。'
import json#工具参数序列化与回解
from ..llm import 语言模型错误 as 大模型错误

__all__=('序列化','不支持')


def 不支持(类型):
    '无法表示的内容'
    raise 大模型错误('DeepSeek OpenAI 兼容线路不能表示 '+类型,'UNSUPPORTED_CONTENT')


def 工具输入(原始):
    'assistant 历史里的工具参数回解成对象；解析不了用空对象，耐久内容不变'
    try:
        return json.loads(原始) if isinstance(原始,str) and len(原始)>0 else {}
    except Exception:
        return {}


def 文本段(块列表):
    '把内容块里的文本块拼成一段；非文本块由调用方决定怎么处理'
    段=[]
    for 内容块 in 块列表:
        种类=内容块.get('type')
        if 种类=='text':
            文本=内容块.get('text') or ''
            if len(文本)>0:
                段.append(文本)
        elif 种类=='image' or 种类=='file':
            不支持(种类+' 内容')
    return '\n'.join(段)


def 序列化(选项,连接,历史):
    '序列化一次完整请求；返回 chat.completions 的请求字典'
    模型=None
    for 条目 in 连接.模型:
        if 条目['id']==选项['model']:
            模型=条目
            break

    消息列表=[]
    系统段=[]
    if 选项.get('system'):
        系统段.append(选项['system'])

    for 消息 in 历史:
        角色=消息.get('role')
        内容块=消息.get('content') or []

        #开发者消息承载工具增删，OpenAI 兼容线路没有对应形态，改成一句文本告知
        if 角色=='developer':
            变更=[]
            for 块 in 内容块:
                种类=块.get('type')
                if 种类=='tool-addition':
                    变更.append('工具 '+str(块.get('toolName'))+' 现在可用。')
                elif 种类=='tool-removal':
                    变更.append('工具 '+str(块.get('toolName'))+' 已停用。')
            if len(变更)>0:
                消息列表.append({'role':'user','content':'\n'.join(变更)})
            continue

        if 角色=='system':
            文本=文本段(内容块)
            if len(文本)>0:
                系统段.append(文本)
            continue

        if 角色=='assistant':
            文本=文本段(内容块)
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
                    不支持('assistant 内容 '+str(种类))
            #没有文本又没有调用时整条丢掉：OpenAI 要求 content 非空，否则历史不合法
            if len(调用)==0 and len(文本)==0:
                continue
            条目={'role':'assistant','content':文本}
            if len(调用)>0:
                条目['tool_calls']=调用
            消息列表.append(条目)
            continue

        if 角色=='tool':
            消息列表.append({'role':'tool','tool_call_id':消息.get('toolCallId'),'content':文本段(内容块)})
            continue

        文本=文本段(内容块)
        if len(文本)>0:
            消息列表.append({'role':'user','content':文本})

    if len(系统段)>0:
        消息列表.insert(0,{'role':'system','content':'\n\n'.join(系统段)})

    #力度：请求显式值优先，其次连接默认。off 走 thinking disabled
    if 选项.get('reasoningEffort') is not None:
        力度=选项['reasoningEffort']
    elif 连接.默认.推理力度 is not None:
        力度=连接.默认.推理力度
    elif 连接.默认.思考=='disabled':
        力度='off'
    else:
        力度='high'
    if 连接.默认.思考=='disabled' and 力度!='off':
        raise 大模型错误('DeepSeek OpenAI 兼容线路 thinking 关闭时不能用推理力度 '+str(力度),'UNSUPPORTED_REASONING_EFFORT')

    上限=选项.get('maxTokens')
    if 上限 is None and 模型 is not None:
        上限=模型.get('maxTokens')
    if 上限 is None:
        上限=连接.最大令牌

    请求体={
        'model':选项['model'],
        'messages':消息列表,
        'stream':True,
        'stream_options':{'include_usage':True},
        'max_tokens':上限,
    }
    if 力度=='off':
        请求体['thinking']={'type':'disabled'}
    else:
        请求体['thinking']={'type':'enabled'}
        请求体['reasoning_effort']=力度
    if 选项.get('temperature') is not None:
        请求体['temperature']=选项['temperature']
    if 选项.get('stop') is not None:
        请求体['stop']=选项['stop']

    工具列表=选项.get('tools')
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
