'请求头、系统提示词与工具模式快照的归一化与格式化'
from __future__ import annotations
lazy import json,re
lazy from .归一化 import 归一化会话日志
lazy from .套件断言 import 工具令牌,系统提示词快照,工具模式快照,断言相等
lazy from .异常 import 会话快照错误

__all__=[
    '归一化头事件','钉住头载荷','从头取工具模式','系统提示词自记录',
    '归一化请求头','归一化系统提示词','系统提示词先于请求','归一化工具模式',
    '格式化工具模式快照','解析工具模式快照','恢复钉住工具模式',
    '格式化系统提示词快照','解析系统提示词快照','初始系统提示词快照',
    '断言子系统提示词快照','头变更计数','解析JSONL记录',
]

def 解析JSONL记录(文本:str)->list:
    '解析非空 JSONL 行'
    return [json.loads(行) for 行 in 文本.split('\n') if 行.strip()!='']

def 归一化头事件(原始日志:str,上下文:dict)->list:
    '归一化请求头载荷同时保留原因'
    事件=[]
    for 行 in 归一化会话日志(原始日志,上下文).split('\n'):
        if 行.strip()=='':
            continue
        记录=json.loads(行)
        if 记录.get('type')=='request/header':
            数据=记录.get('data') or {}
            事件.append({'header':数据.get('header'),'reason':数据.get('reason')})
    return 事件

def 钉住头载荷(原始日志:str,上下文:dict)->list:
    '拥有 sidecar 内容的头修订'
    return [事件['header'] for 事件 in 归一化头事件(原始日志,上下文) if 事件['reason']!='series']

def 从头取工具模式(请求头列表:list)->list:
    '从归一化头序列提取每个数组值工具目录'
    结果=[]
    for 头 in 请求头列表:
        if not isinstance(头,dict):
            continue
        工具=头.get('tools')
        if isinstance(工具,list):
            结果.append(工具)
    return 结果

def 系统提示词自记录(记录:dict)->str|None:
    '一条已解析 system/message 的渲染提示词文本'
    if 记录.get('type')!='system/message':
        return None
    数据=记录.get('data') or {}
    消息=数据.get('message') or {}
    内容=消息.get('content')
    if not isinstance(内容,list):
        return None
    if len(内容)==0:
        return ''
    块=内容[0] if len(内容)>0 else None
    return 块.get('text') if isinstance(块,dict) and isinstance(块.get('text'),str) else None

def 归一化请求头(原始日志:str,上下文:dict)->list:
    '会话 JSONL 中每个 request/header 的 data.header 载荷'
    return [事件['header'] for 事件 in 归一化头事件(原始日志,上下文)]

def 归一化系统提示词(原始日志:str,上下文:dict)->list:
    '每个 system/message 的归一化提示词文本，按日志顺序'
    结果=[]
    for 记录 in 解析JSONL记录(归一化会话日志(原始日志,上下文)):
        提示=系统提示词自记录(记录)
        if 提示 is not None:
            结果.append(提示)
    return 结果

def 系统提示词先于请求(原始日志:str)->bool:
    '首个 request/header（若有）是否跟在 system/message 之后'
    类型列表=[记录.get('type') for 记录 in 解析JSONL记录(原始日志)]
    try:
        首头=类型列表.index('request/header')
    except ValueError:
        return True
    try:
        首提示=类型列表.index('system/message')
    except ValueError:
        return False
    return 首提示<首头

def 归一化工具模式(原始日志:str,上下文:dict)->list:
    '请求头携带的归一化工具 schema 数组'
    return 从头取工具模式(归一化请求头(原始日志,上下文))

def 格式化工具模式快照(初始:object,变更:list|None=None)->str:
    '把完整工具 schema 序列渲染为规范可读 JSON'
    if 变更 is None:
        变更=[]
    return json.dumps({'initial':初始,'changes':变更},ensure_ascii=False,indent=2)+'\n'

def 解析工具模式快照(快照:str)->dict:
    '解析并校验工具 schema sidecar'
    解析=json.loads(快照)
    if not isinstance(解析,dict):
        raise 会话快照错误('acp-snapshot: 工具模式快照必须是对象')
    初始=解析.get('initial')
    变更=解析.get('changes')
    if not isinstance(初始,list) or not isinstance(变更,list) or not all(isinstance(项,list) for 项 in 变更):
        raise 会话快照错误('acp-snapshot: 工具模式快照必须带数组型的 initial 与 changes 字段')
    return {'initial':初始,'changes':变更}

def 恢复钉住工具模式(头:dict,模式列表:list)->dict:
    '把一个 sidecar schema 集恢复进标记化钉头'
    if not isinstance(头,dict):
        raise 会话快照错误('acp-snapshot: 钉住的请求头必须是对象')
    if 头.get('tools')!=工具令牌:
        raise 会话快照错误(f'acp-snapshot：钉住的请求头 tools 必须等于 {工具令牌}')
    return {**头,'tools':list(模式列表)}

系统提示词变更标记='\n<!-- system/message change '#系统消息变更标记前缀

def 格式化系统提示词快照(提示词:str,变更:list|None=None)->str:
    '把归一化提示词渲染为仓库友好的 Markdown 快照'
    if 变更 is None:
        变更=[]
    快照=提示词 if 提示词.endswith('\n') else 提示词+'\n'
    for 索引,改 in enumerate(变更):
        快照+=f'{系统提示词变更标记}{索引+1} -->\n\n'
        快照+=改 if 改.endswith('\n') else 改+'\n'
    return 快照

def 解析系统提示词快照(快照:str)->dict:
    '把提示词 sidecar 拆成初始提示词与每次后续变更'
    段=re.split(r'\n<!-- system/message change [1-9]\d* -->\n\n',快照)
    return {'initial':段[0],'changes':段[1:]}

def 初始系统提示词快照(快照:str)->str:
    '返回可能多提示词快照的初始提示词部分'
    return 解析系统提示词快照(快照)['initial']

def 断言子系统提示词快照(伴随:str,类钉:str,标签:str):
    '拒绝无法拥有不同规范提示词文本的子提示词 sidecar'
    if 伴随.strip()=='':
        raise 会话快照错误(f'{标签} 必须钉住一段非空提示')
    if not 伴随.endswith('\n'):
        raise 会话快照错误(f'{标签} 必须以换行结束')
    if 伴随==类钉:
        raise 会话快照错误(f'{标签} 必须与其类别钉住项不同')

def 头变更计数(原始日志:str)->int:
    '统计会话 JSONL 中变更 request/header 快照数'
    计数=0
    for 行 in 原始日志.split('\n'):
        if 行.strip()=='':
            continue
        记录=json.loads(行)
        if 记录.get('type')=='request/header' and (记录.get('data') or {}).get('reason')=='change':
            计数+=1
    return 计数
