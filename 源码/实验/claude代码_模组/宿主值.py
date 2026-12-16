'宿主操作里的小值处理：内容块文本、工具结果投影、工具全名与目录项映射'
import json
from .值 import 记录

__all__=['模组工具名','块文本','工具调用结果来自','参数对象','会话消息列表','种类名','尺寸','读取输出']

def 模组工具名(插件,工具):
    '模型看见的全名：mcp__插件__工具'
    return 'mcp__'+插件+'__'+工具#MCP 式拼法

def 块文本(内容):
    '把内容块里的文本接起来'
    if not isinstance(内容,(list,tuple)):
        return ''
    段=[]
    for 内容块 in 内容:
        if isinstance(内容块,dict) and 内容块.get('type')=='text':
            段.append(内容块['text'] if isinstance(内容块.get('text'),str) else '')
    return ''.join(段)

def 工具调用结果来自(结果):
    '宿主工具结果投影成 tool.call 的 result。失败带 isError'
    文本=块文本(结果.get('content') if isinstance(结果,dict) else None)
    if isinstance(结果,dict) and 结果.get('isError') is True:
        return {'result':文本,'isError':True}
    return {'result':文本}

def 参数对象(原始):
    '模型的 JSON 参数。解析不了就当空对象'
    try:
        return 记录(json.loads(原始))
    except Exception:#截断或坏掉
        return {}

def 会话消息列表(消息们,别名):
    '只留用户和助手，工具名翻译成模组看见的名字'
    出来=[]
    for 消息 in 消息们:
        if not isinstance(消息,dict) or 消息.get('role') not in ('user','assistant'):
            continue
        内容=消息.get('content') if isinstance(消息.get('content'),(list,tuple)) else []
        调用=[]
        for 内容块 in 内容:
            if isinstance(内容块,dict) and 内容块.get('type')=='tool-call':
                调用.append({
                    'tool_use_id':内容块.get('id'),
                    'tool':别名.转到模组名(内容块.get('name')),
                    'input':参数对象(内容块.get('arguments') if isinstance(内容块.get('arguments'),str) else '{}'),
                })
        出来.append({'role':消息['role'],'text':块文本(内容),'toolUses':调用})
    return 出来

def 种类名(类型):
    '文件种类换成 Claude Code 的词'
    if 类型=='file':
        return 'file'
    if 类型=='directory':
        return 'dir'
    return 'other'

def 尺寸(信息):
    '没有尺寸时为 0'
    if not isinstance(信息,dict):
        return 0
    大小=信息.get('size')
    if isinstance(大小,bool) or not isinstance(大小,(int,float)):
        return 0
    return 大小

def 读取输出(读取器):
    '从已收集的流开头读文本'
    if 读取器 is None:
        return ''
    片=读取器.自偏移读取(0)
    if isinstance(片,dict) and isinstance(片.get('text'),str):
        return 片['text']
    return ''
