'按配置路由能力把系统快照与对话轮次映射到 Messages'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,base64
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...llm import 语言模型错误
lazy from ...llm import 附件引用工具
lazy from ..模型与定价.回放 import 回放工具
if 仅类型检查:
    from ....附件.附件 import 请求图像附件

__all__=['消息序列化器']

class 消息序列化器:
    '一次 Messages 请求的组装。历史与图片表来自调用方的线协议边界'
    def __init__(自身,选项:dict,连接:dict,历史:list,图片表:dict,访问:可调用|None,回放降级:可调用|None,文件标识表:dict|None):
        '记下请求选项、连接快照、历史与图片解析结果'
        自身.选项=选项
        自身.连接=连接
        自身.历史=历史
        自身.图片表=图片表
        自身.访问=访问
        自身.回放降级=回放降级
        自身.文件标识表=文件标识表
        自身.模型=自身.找目录条目()
        自身.历史内=自身.模型 is not None and 自身.模型.get('systemPromptUpdate')=='in-history'
        自身.消息列表=[]
        自身.历史系统=None
        自身.系统更新=[]

    @staticmethod
    def 不支持(类型:str):
        '无法表示的内容'
        raise 语言模型错误('DeepSeek 消息无法表示 '+类型,'UNSUPPORTED_CONTENT')

    @staticmethod
    def 工具输入(原始:str)->dict:
        'Messages 无法表示的历史参数用空对象；耐久内容不变'
        try:
            解析值=json.loads(原始)
        except Exception:
            return {}
        if isinstance(解析值,dict):
            return 解析值
        return {}

    def 找目录条目(自身)->dict|None:
        '按 id 找这一代连接里的目录条目'
        for 条目 in 自身.连接['models']:
            if 条目['id']==自身.选项['model']:
                return 条目
        return None

    def 助手块(自身,消息:dict)->list:
        '助手块转线路块'
        回放=回放工具.读取(消息,自身.选项['model'],自身.回放降级)
        结果=[]
        下标=0
        for 内容块 in 消息['content']:
            种类=内容块['type']
            if 种类=='text':
                结果.append({'type':'text','text':内容块['text']})
            elif 种类=='reasoning':
                条目={'type':'thinking','thinking':内容块['text']}
                签名=None
                if 回放 is not None and 下标<len(回放):
                    签名=回放[下标]['signature'] if 'signature' in 回放[下标] else None
                if 签名 is not None:
                    条目['signature']=签名
                结果.append(条目)
            elif 种类=='tool-call':
                结果.append({
                    'type':'tool_use',
                    'id':内容块['id'],
                    'name':内容块['name'],
                    'input':自身.工具输入(内容块['arguments']),
                })
            else:
                自身.不支持('助手内容 '+str(种类))
            下标+=1
        return 结果

    def 输入(自身,块列表:list)->list:
        '用户与工具结果内容'
        结果=[]
        for 内容块 in 块列表:
            种类=内容块['type']
            if 种类=='text':
                if 内容块['text']:
                    结果.append({'type':'text','text':内容块['text']})
                continue
            if 种类=='reasoning' or 种类=='tool-call':
                continue
            if 种类!='image':
                自身.不支持('用户或工具结果内容 '+str(种类))
            附件号=内容块['attachment']['attachmentId']
            版本:请求图像附件|None=自身.图片表[附件号] if 附件号 in 自身.图片表 else None
            if 版本 is None:
                raise 语言模型错误('DeepSeek 消息请求缺少图片','INVALID_REQUEST')
            文件号=None
            if 自身.文件标识表 is not None:
                文件号=自身.文件标识表[附件号] if 附件号 in 自身.文件标识表 else None
                if 文件号 is None:
                    raise 语言模型错误('DeepSeek 消息请求缺少文件 id','INVALID_REQUEST')
            访问=自身.访问(内容块['attachment']) if 自身.访问 is not None else None
            结果.append({'type':'text','text':附件引用工具.请求图片句柄文案(内容块['attachment'],版本,访问)})
            if 文件号 is None:
                结果.append({
                    'type':'image',
                    'source':{
                        'type':'base64',
                        'media_type':版本.媒体类型,
                        'data':base64.b64encode(版本.数据).decode('ascii'),
                    },
                })
            else:
                结果.append({'type':'image','source':{'type':'file','file_id':文件号}})
        return 结果

    def 冲刷系统更新(自身):
        '系统更新必须跟在用户或工具结果轮次后'
        if len(自身.系统更新)==0:
            return
        if len(自身.消息列表)==0 or 自身.消息列表[-1]['role']!='user':
            自身.不支持('系统更新前面没有用户或工具结果轮次')
        自身.消息列表.extend(自身.系统更新)
        自身.系统更新.clear()

    def 追加开发者轮次(自身,消息:dict):
        '开发者消息排成待冲刷的 system 轮次'
        内容=[]
        for 内容块 in 消息.get('content') or []:
            种类=内容块.get('type')
            if 种类=='text':
                if len(内容块.get('text') or '')>0:
                    内容.append({'type':'text','text':内容块['text']})
            elif 种类=='tool-addition':
                内容.append({'type':'tool_addition','tool':{'type':'tool_reference','name':内容块['toolName']}})
            elif 种类=='tool-removal':
                内容.append({'type':'tool_removal','tool':{'type':'tool_reference','name':内容块['toolName']}})
            else:
                自身.不支持('开发者内容 '+str(种类))
        if len(内容)>0:
            自身.系统更新.append({'role':'system','content':内容})

    def 追加轮次(自身,消息:dict):
        '把一条非开发者消息并进线路消息列表'
        内容表=消息.get('content') or []
        if any(内容块.get('type')=='tool-addition' or 内容块.get('type')=='tool-removal' for 内容块 in 内容表):
            自身.不支持('开发者消息之外的工具变更块')
        if 消息.get('role')=='system':
            文本块=[内容块 for 内容块 in 消息['content'] if 内容块.get('type')=='text']
            if len(文本块)!=len(消息['content']):
                自身.不支持('非文本系统消息')
            文本=''.join(内容块['text'] for 内容块 in 文本块)
            if 自身.历史内 and len(自身.消息列表)>0:
                if len(文本)==0:
                    自身.不支持('历史内的空系统更新')
                自身.系统更新.append({'role':'system','content':[{'type':'text','text':文本}]})
            else:
                自身.历史系统=文本
            return
        if 消息.get('role')=='assistant':
            自身.冲刷系统更新()
            内容=自身.助手块(消息)
        elif 消息.get('role')=='tool':
            条目={'type':'tool_result','tool_use_id':消息['toolCallId'],'content':自身.输入(内容表)}
            if 消息.get('isError') is not None:
                条目['is_error']=消息['isError']
            内容=[条目]
        else:
            内容=[]
            for 内容块 in 内容表:
                内容.extend(自身.输入([内容块]))
        if 消息.get('role')=='user' and len(内容)==0:
            return
        线路角色='user' if 消息.get('role')=='tool' else 消息['role']
        if len(自身.消息列表)>0 and 自身.消息列表[-1]['role']==线路角色:
            自身.消息列表[-1]['content'].extend(内容)
        else:
            自身.消息列表.append({'role':线路角色,'content':内容})

    def 校验工具配对(自身):
        '工具调用和紧随的结果必须成对，缺一则拒绝'
        未决=set()
        for 消息 in 自身.消息列表:
            if 消息['role']=='assistant':
                调用=[内容块 for 内容块 in 消息['content'] if 内容块.get('type')=='tool_use']
                未决=set(内容块['id'] for 内容块 in 调用)
                if len(未决)!=len(调用):
                    raise 语言模型错误('DeepSeek 消息出现重复的工具调用 id','INVALID_REQUEST')
            elif 消息['role']=='user':
                结果块=[内容块 for 内容块 in 消息['content'] if 内容块.get('type')=='tool_result']
                for 结果 in 结果块:
                    if 结果['tool_use_id'] not in 未决:
                        raise 语言模型错误('DeepSeek 消息的工具结果没有对应的调用','INVALID_REQUEST')
                    未决.remove(结果['tool_use_id'])
                if len(未决)>0:
                    raise 语言模型错误('DeepSeek 消息的工具调用需要紧随其后的结果','INVALID_REQUEST')
                消息['content']=结果块+[内容块 for 内容块 in 消息['content'] if 内容块.get('type')!='tool_result']
        if len(未决)>0:
            raise 语言模型错误('DeepSeek 消息历史以未解决的工具调用结束','INVALID_REQUEST')

    def 解析力度(自身)->str:
        '力度优先用请求显式值，其次连接默认；off 关闭 thinking'
        默认=自身.连接['defaults']
        显式=自身.选项['reasoningEffort'] if 'reasoningEffort' in 自身.选项 else None
        if 显式 is not None:
            力度=显式
        elif 默认.get('reasoningEffort') is not None:
            力度=默认['reasoningEffort']
        elif 默认.get('thinking')=='disabled':
            力度='off'
        else:
            力度='high'
        if 力度 not in ('off','low','high','max') or (默认.get('thinking')=='disabled' and 力度!='off'):
            raise 语言模型错误('DeepSeek 消息不支持推理力度 '+str(力度),'UNSUPPORTED_REASONING_EFFORT')
        return 力度

    def 解析上限(自身)->int|float:
        '请求显式上限优先，其次目录条目，最后连接默认'
        上限=自身.选项['maxTokens'] if 'maxTokens' in 自身.选项 else None
        if 上限 is None and 自身.模型 is not None:
            上限=自身.模型['maxTokens'] if 'maxTokens' in 自身.模型 else None
        if 上限 is None:
            上限=自身.连接['maxTokens']
        return 上限

    def 组装(自身)->dict:
        '用已准备的图片字节序列化一次完整请求'
        for 消息 in 自身.历史:
            if 消息.get('role')=='developer':
                自身.追加开发者轮次(消息)
            else:
                自身.追加轮次(消息)
        自身.冲刷系统更新()
        自身.校验工具配对()
        力度=自身.解析力度()
        系统段=[文本段 for 文本段 in (自身.选项.get('system'),自身.历史系统) if 文本段]
        系统='\n\n'.join(系统段)
        请求体={
            'model':自身.选项['model'],
            'stream':True,
            'messages':自身.消息列表,
            'max_tokens':自身.解析上限(),
            'thinking':{'type':'disabled' if 力度=='off' else 'enabled'},
        }
        if 力度!='off':
            请求体['output_config']={'effort':力度}
        if len(系统)>0:
            请求体['system']=系统
        if 自身.选项.get('temperature') is not None:
            请求体['temperature']=自身.选项['temperature']
        if 自身.选项.get('stop') is not None:
            请求体['stop_sequences']=自身.选项['stop']
        工具列表=自身.选项.get('tools')
        if 工具列表 is not None:
            线路工具=[]
            for 工具 in 工具列表:
                条目={'name':工具['name'],'description':工具['description'],'input_schema':工具['parameters']}
                if 工具.get('deferLoading') is True:
                    条目['defer_loading']=True
                线路工具.append(条目)
            请求体['tools']=线路工具
        return 请求体
