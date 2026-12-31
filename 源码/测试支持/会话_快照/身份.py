from __future__ import annotations
lazy import json,re
lazy from dataclasses import dataclass as 数据类

__all__=['脱敏会话快照标识']#仅中文公开名

UUID片段模式=re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',re.I)
旧式令牌模式=re.compile(r'^\{\{(?:sessionId|messageId)\}\}$')
规范令牌模式=re.compile(r'^\{\{(session|message|approval|workflow|command|rpc|retry|id):([1-9]\d*)\}\}$')
标识键模式=re.compile(r'(?:^id$|Id$|Ids$)')
文中消息模式=re.compile(r'\bas message ([0-9a-f-]{36})\b',re.I)
匿名用户模式=re.compile(r'\bAnonymous user: ([0-9a-f-]{36})\b',re.I)

def 是否记录(值:object)->bool:
    '值是否为非数组对象'
    return isinstance(值,dict)


@数据类(frozen=True)
class 日志解析:
    '一份 JSONL 拆开的记录和原文是否以换行结束'
    记录:list
    有尾换行:bool

def 解析日志(日志:str)->日志解析:
    '按行解析 JSONL'
    记录列表=[json.loads(行) for 行 in 日志.splitlines() if 行.strip()!='']
    return 日志解析(记录列表,日志.endswith('\n'))

def 消息标识(值:object)->str|None:
    '识别消息对象形态的 id'
    if not 是否记录(值):
        return None
    if not isinstance(值.get('id'),str):
        return None
    if not isinstance(值.get('role'),str):
        return None
    if not isinstance(值.get('content'),list):
        return None
    if not 是否记录(值.get('source')):
        return None
    return 值['id']

def 是脱敏候选(值:str)->bool:
    '字符串是否为脱敏候选'
    return bool(UUID片段模式.search(值) or 旧式令牌模式.match(值) or 规范令牌模式.match(值))

def 脱敏会话快照标识(日志列表:list)->list:
    '替换易变不透明 id，同时跨父与其子日志保持相等关系'
    已解析=[解析日志(日志) for 日志 in 日志列表]
    令牌表={}
    种类计数={}
    def 认领(值:object,种类:str,始终:bool=False):
        '为值分配类型化令牌'
        if not isinstance(值,str) or 值=='' or 值 in 令牌表:
            return
        if not 始终 and not 是脱敏候选(值):
            return
        规范=规范令牌模式.match(值)
        if 规范 is not None:
            规范种类=规范.group(1)
            序=int(规范.group(2))
            种类计数[规范种类]=max(种类计数.get(规范种类,0),序)
            令牌表[值]=值
            return
        下一=种类计数.get(种类,0)+1
        种类计数[种类]=下一
        令牌表[值]=f'{{{{{种类}:{下一}}}}}'
    for 日志 in 已解析:#认领会话头
        头=日志.记录[0] if 日志.记录 else None
        if 头 is not None and 头.get('type')=='session':
            认领(头.get('id'),'session',True)
    def 收集(值:object,记录类型:str|None=None):
        '递归收集身份字段'
        #字符串只认领散文里的消息 id 和匿名用户
        if isinstance(值,str):
            for 匹配 in 文中消息模式.finditer(值):
                认领(匹配.group(1),'message')
            for 匹配 in 匿名用户模式.finditer(值):
                认领(匹配.group(1),'id')
            return
        #数组继续递归；记录再按字段种类认领
        if isinstance(值,list):
            for 项 in 值:
                收集(项,记录类型)
            return
        if not 是否记录(值):
            return
        消息=消息标识(值)
        if 消息 is not None:
            认领(消息,'message')
        for 子键,项 in 值.items():
            if 记录类型 in ('approval/asked','approval/decided'):
                if 子键=='id':
                    认领(项,'approval')
            elif 子键=='commandId':
                认领(项,'command',True)
            elif 子键=='rpcId':
                认领(项,'rpc',True)
            elif 子键=='retryId':
                认领(项,'retry')
            elif 子键=='runId':
                认领(项,'workflow')
            elif 标识键模式.search(子键):
                认领(项,'id')
            收集(项,记录类型)
    for 日志 in 已解析:#收集全部
        for 记录 in 日志.记录:
            收集(记录,记录.get('type'))
    替换表=sorted(令牌表.items(),key=lambda 项:len(项[0]),reverse=True)#长优先替换
    def 替换(值:object)->object:
        '递归应用令牌替换'
        if isinstance(值,str):
            if 值 in 令牌表:
                return 令牌表[值]
            输出=值
            for 源,令牌 in 替换表:
                输出=输出.replace(源,令牌)
            return 输出
        if isinstance(值,list):
            return [替换(项) for 项 in 值]
        if 是否记录(值):
            return {键:替换(项) for 键,项 in 值.items()}
        return 值
    结果=[]
    for 日志 in 已解析:
        内容='\n'.join(json.dumps(替换(记录),ensure_ascii=False,separators=(',',':')) for 记录 in 日志.记录)
        结果.append(内容+'\n' if 日志.有尾换行 else 内容)
    return 结果
