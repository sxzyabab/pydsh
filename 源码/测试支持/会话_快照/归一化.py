from __future__ import annotations
lazy import json,re
lazy from ...内核.会话 import 序号范围工具
lazy from .身份 import 脱敏会话快照标识
lazy from ..llm_回放 import 会话夹具工具
lazy from .异常 import 会话快照错误

__all__=[
    '提取快照溢出路径','令牌化会话夹具工作目录','归一化标准输出','归一化会话日志',
    '归一化会话快照','归一化会话快照列表','擦除系统提示词','擦除工具模式','擦除模型请求主体','擦除请求头','擦除会话快照',
]

会话标识令牌='{{sessionId}}'
消息标识令牌='{{messageId}}'
已用令牌='{{usedTokens}}'
工作目录令牌='{{cwd}}'
系统令牌='{{system}}'
工具令牌='{{tools}}'
事件时间令牌='{{eventTime}}'
省略字节令牌='{{eventOmittedBytes}}'
打包块行类型=frozenset(['text-chunks','reasoning-chunks','tool-call-chunks'])
工作目录根路径模式=re.compile(r'\{\{cwd\}\}(?:[\\/][^\s<>"\'`]+)+')
路径标签模式=re.compile(r'(<path>)([^<]*)(</path>)')
附加说明路径模式=re.compile(r'(Additional instructions from: )([^\r\n]+)')
嵌入事件时间模式=re.compile(r'^(  "time": )\d+(?=,\r?$)',re.M)
省略字节文案模式=re.compile(r'(\r?\n\r?\n\(Omitted )\d+( bytes\.)')
目标事件区域模式=re.compile(
    r'^Session [^\r\n]+ — [^\r\n]+\r?\nTarget event seq \d+:\r?\n```json\r?\n\{\r?\n[\s\S]*?(?=\r?\n```(?:\r?\n|$)|\r?\n\r?\n\(Omitted )',
)
路径文本边界模式=re.compile(r'[\s<>\'"`()\[\]{},;:!?=]')
文件URI前缀模式=re.compile(r'(?:^|[^a-z0-9+.-])file:\/\/\/?$',re.I)
UUID模式=re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',re.I)
本地溢出路径模式=re.compile(
    r'\{\{cwd\}\}[\\/]+\.spill[\\/]+session-[0-9a-f]{12}[\\/]+[0-9a-f]{12}-([A-Za-z0-9._~-]+?)'
    +r'(?=\. Use read with offset/limit|[\s)"]|\\+"|$)',
)
快照溢出路径模式=re.compile(
    r'(?:[A-Za-z]:)?[\\/]+(?:tmp|t)[\\/]+(?:dsh-acp-snap-[0-9a-f]{9}|dsh-acp-snapshot-spill)[\\/]+session-[0-9a-f]{12}[\\/]+[0-9a-f]{12}-([A-Za-z0-9._~-]+?)'
    +r'(?=\. Use read with offset/limit|[\s)"]|\\+"|$)',
)
def 是否打包行(记录:dict)->bool:
    '是否打包 fixture 行'
    return isinstance(记录.get('type'),str) and 记录['type'] in 打包块行类型

def 省略信封(记录:dict):
    '删除仅持久化信封字段'
    记录.pop('seq',None)
    记录.pop('time',None)
    记录.pop('seq0',None)
    记录.pop('time0',None)

def 归一化反馈时钟(记录:dict):
    '只动服务时钟，不动用户撰写载荷'
    if 记录.get('type')!='feedback/message-put' or not isinstance(记录.get('data'),dict):
        return
    条目=记录['data'].get('item')
    if not isinstance(条目,dict):
        return
    if 'createdAt' in 条目:
        条目['createdAt']=0
    if 'updatedAt' in 条目:
        条目['updatedAt']=0

def 规范化嵌入路径(值:str)->str:
    '仅在生成的带路径文本标记内转换分隔符'
    值=路径标签模式.sub(lambda 匹配:匹配.group(1)+匹配.group(2).replace('\\','/')+匹配.group(3),值)
    return 附加说明路径模式.sub(lambda 匹配:匹配.group(1)+匹配.group(2).replace('\\','/'),值)

def 提取快照溢出路径(内容:str)->dict:
    '从会话日志提取每个快照模式溢出路径'
    结果={}
    for 匹配 in 快照溢出路径模式.finditer(内容):
        名=匹配.group(1)
        if 名 is None:
            continue
        结果[名]=匹配.group(0)
    return 结果

def 工作目录拼写(上下文:dict)->list:
    '返回生成 cwd 的每一种已知拼写，最具体优先'
    基础=list({上下文['cwd'],*(上下文.get('cwdAliases') or [])})
    基础=[拼 for 拼 in 基础 if 拼]
    mac别名=[f'/private{拼}' for 拼 in 基础 if 拼.startswith('/') and not 拼.startswith('/private/')]
    return sorted({*基础,*mac别名},key=len,reverse=True)

def 是工作目录匹配(值:str,起点:int,长度:int)->bool:
    '嵌入的 cwd 匹配是否在路径/文本边界起止'
    前=值[起点-1] if 起点>0 else None
    后=值[起点+长度] if 起点+长度<len(值) else None
    后后=值[起点+长度+1] if 起点+长度+1<len(值) else None
    起合法=前 is None or 路径文本边界模式.match(前) or 文件URI前缀模式.search(值[:起点]) is not None
    止合法=后 is None or 后 in '/\\' or 路径文本边界模式.match(后) or (后=='.' and (后后 is None or 路径文本边界模式.match(后后)))
    return 起合法 and 止合法

def 替换工作目录拼写(值:str,拼写:str,替换:str)->str:
    '替换一种 cwd 拼写，而不匹配仅共享其前缀的更长路径段'
    游标=0
    输出=''
    while 游标<len(值):
        匹配=值.find(拼写,游标)
        if 匹配<0:
            return 输出+值[游标:]
        结束=匹配+len(拼写)
        if 是工作目录匹配(值,匹配,len(拼写)):
            输出+=值[游标:匹配]+替换
            游标=结束
        else:
            输出+=值[游标:结束]
            游标=结束
    return 输出

def 替换工作目录(值:str,上下文:dict,替换:str)->str:
    '用稳定令牌替换每一种已知 cwd 拼写'
    输出=值
    for 拼写 in 工作目录拼写(上下文):
        输出=替换工作目录拼写(输出,拼写,替换)
    return 输出

def 擦除字符串(值:str,上下文:dict,路径模式:str,身份模式:str)->str:
    '在字符串中用稳定令牌替换 cwd、会话 id 与散落 UUID'
    输出=替换工作目录(值,上下文,工作目录令牌)
    输出=输出.replace(f'/private{工作目录令牌}',工作目录令牌)
    if 路径模式=='canonical':
        输出=工作目录根路径模式.sub(lambda 匹配:匹配.group(0).replace('\\','/'),输出)
        输出=规范化嵌入路径(输出)
    输出=本地溢出路径模式.sub(lambda 匹配:f"{{{{spillLocator:{匹配.group(1)}}}}}",输出)
    输出=快照溢出路径模式.sub(lambda 匹配:f"{{{{spillLocator:{匹配.group(1)}}}}}",输出)
    if 目标事件区域模式.search(输出):
        输出=目标事件区域模式.sub(lambda 匹配:嵌入事件时间模式.sub(rf'\g<1>{事件时间令牌}',匹配.group(0)),输出)
        输出=省略字节文案模式.sub(rf'\g<1>{省略字节令牌}\g<2>',输出)
    if 身份模式=='legacy':
        for 标识 in 上下文['sessionIds']:
            输出=输出.replace(标识,会话标识令牌)
        输出=UUID模式.sub(会话标识令牌,输出)
    return 输出

def 擦除值(值:object,上下文:dict,路径模式:str,身份模式:str,键:object=None)->object:
    '递归擦除已解析 JSON 值'
    if isinstance(值,str):
        if 身份模式=='legacy' and 键=='messageId':
            return 消息标识令牌
        已擦=擦除字符串(值,上下文,路径模式,身份模式)
        return 已擦.replace('\\','/') if 路径模式=='canonical' and 键=='path' else 已擦
    if isinstance(值,list):
        return [擦除值(项,上下文,路径模式,身份模式) for 项 in 值]
    if isinstance(值,dict):
        输出={子键:擦除值(子值,上下文,路径模式,身份模式,子键) for 子键,子值 in 值.items()}
        if 值.get('sessionUpdate')=='usage_update' and isinstance(值.get('used'),(int,float)):
            输出['used']=已用令牌
        return 输出
    return 值

def 转义正则(值:str)->str:
    '转义字面路径段'
    return re.escape(值)

def 令牌化夹具字符串(值:str,上下文:dict,基名:str)->str:
    '替换末段为生成 cwd basename 的任意绝对拼写'
    精确=替换工作目录(值,上下文,工作目录令牌)
    绝对=re.compile(
        rf'(?:[A-Za-z]:)?[\\/](?:[^\\/\s<>"]+[\\/])*{转义正则(基名)}'
        +r'(?=$|[\\/\s<>\'"()\[\]{},;:!?=])',
    )
    return 绝对.sub(工作目录令牌,精确).replace(f'/private{工作目录令牌}',工作目录令牌)

def 令牌化夹具值(值:object,上下文:dict,基名:str)->object:
    '递归替换生成 cwd 拼写'
    if isinstance(值,str):
        return 令牌化夹具字符串(值,上下文,基名)
    if isinstance(值,list):
        return [令牌化夹具值(项,上下文,基名) for 项 in 值]
    if isinstance(值,dict):
        return {键:令牌化夹具值(项,上下文,基名) for 键,项 in 值.items()}
    return 值

def 令牌化会话夹具工作目录(原始日志:str)->str:
    '把生成工作区存为 {{cwd}} 同时保留每一个其他会话值'
    行列表=原始日志.split('\n')
    首行=next((行 for 行 in 行列表 if 行.strip()!=''),None)
    头=json.loads(首行) if 首行 is not None else {}
    工作目录=头['cwd'] if isinstance(头.get('cwd'),str) else ''
    基名=工作目录.replace('\\','/').rstrip('/').split('/')[-1] if 工作目录 else ''
    if 基名=='':
        raise 会话快照错误('acp-snapshot: cannot tokenize a cwd without a basename')
    上下文={'sessionIds':[],'cwd':工作目录}
    return '\n'.join(
        行 if 行.strip()=='' else json.dumps(令牌化夹具值(json.loads(行),上下文,基名),ensure_ascii=False,separators=(',',':'))
        for 行 in 行列表
    )

def 归一化标准输出(原始标准出:str,上下文:dict,选项:dict|None=None)->str:
    '把原始 stdout transcript 归一化为稳定期望输出'
    if 选项 is None:
        选项={}
    路径模式=选项.get('cwdPathMode') or 'canonical'
    身份模式=选项.get('identityMode') or 'legacy'
    行列表=[行 for 行 in 原始标准出.split('\n') if 行.strip()!='']
    标识序={}
    def 稳定标识(标识:object)->int:
        '按首次出现映射到序号'
        键=json.dumps(标识,ensure_ascii=False)
        if 键 not in 标识序:
            标识序[键]=len(标识序)+1
        return 标识序[键]
    帧列表=[]
    for 行 in 行列表:
        帧=json.loads(行)
        if 'id' in 帧 and 帧['id'] is not None:
            帧['id']=稳定标识(帧['id'])
        帧列表.append(擦除值(帧,上下文,路径模式,身份模式))
    return '\n'.join(json.dumps(帧,ensure_ascii=False,separators=(',',':')) for 帧 in 帧列表)+'\n'

def 解码序号范围(值:object)->object:
    '展开 sourceEventSeqs；非法形态原样返回以兼容归一化擦除'
    if not isinstance(值,list):
        return 值
    try:
        return 序号范围工具.解码序号范围(值)
    except TypeError:
        return 值

def 归一化会话日志(原始日志:str,上下文:dict,选项:dict|None=None)->str:
    '将会话 JSONL 日志归一化为稳定期望输出'
    if 选项 is None:
        选项={}
    路径模式=选项.get('cwdPathMode') or 'canonical'
    身份模式=选项.get('identityMode') or 'legacy'
    行列表=[行 for 行 in 原始日志.split('\n') if 行.strip()!='']
    记录列表=[]
    # 会话头、打包行和普通事件上的时间锚先归零
    for 行 in 行列表:
        记录=json.loads(行)
        if 记录.get('type')=='session':
            if 'createdAt' in 记录:
                记录['createdAt']=0
        elif 是否打包行(记录):
            if 'time0' in 记录:
                记录['time0']=0
            数据=记录.get('data')
            if isinstance(数据,dict) and isinstance(数据.get('dt'),list):
                数据['dt']=[0]*len(数据['dt'])
        elif 'time' in 记录:
            记录['time']=0

        # 助手流、hook、目标和子目录上的时钟同样归零
        if 记录.get('type') in ('assistant/message','assistant/attempt') and isinstance(记录.get('data'),dict):
            流=记录['data'].get('stream')
            if isinstance(流,list):
                for 成员 in 流:
                    if not isinstance(成员,dict):
                        continue
                    if isinstance(成员.get('time'),(int,float)):
                        成员['time']=0
                    if isinstance(成员.get('time0'),(int,float)):
                        成员['time0']=0
                    if isinstance(成员.get('dt'),list):
                        成员['dt']=[0]*len(成员['dt'])
        if 记录.get('type')=='hook/result' and isinstance(记录.get('data'),dict):
            if 'durationMs' in 记录['data']:
                记录['data']['durationMs']=0
        归一化反馈时钟(记录)
        if 记录.get('type')=='goal/change' and isinstance(记录.get('data'),dict):
            if 'createdAt' in 记录['data']:
                记录['data']['createdAt']=0
            if 'updatedAt' in 记录['data']:
                记录['data']['updatedAt']=0
        if 记录.get('type')=='subagent/catalog' and isinstance(记录.get('data'),dict):
            if 'childCreatedAt' in 记录['data']:
                记录['data']['childCreatedAt']=0

        # 溯源序号展开之后再擦身份，最后拼回 JSONL
        if 'sourceEventSeqs' in 记录:
            记录['sourceEventSeqs']=解码序号范围(记录['sourceEventSeqs'])
        记录列表.append(擦除值(记录,上下文,路径模式,身份模式))
    return '\n'.join(json.dumps(记录,ensure_ascii=False,separators=(',',':')) for 记录 in 记录列表)+'\n'

def 重打包会话快照(原始日志:str)->str:
    '紧凑流嵌在事件数据里，持久化冲刷边界不能改行布局'
    行列表=[行 for 行 in 原始日志.split('\n') if 行.strip()!='']
    头=行列表.pop(0)
    正文=[]
    for 行 in 行列表:
        记录=json.loads(行)
        省略信封(记录)
        正文.append(json.dumps(记录,ensure_ascii=False,separators=(',',':')))
    return '\n'.join([头,*正文,''])

def 擦除模型请求内容(原始日志:str,选项:dict)->str:
    '变换所选模型请求载荷'
    行列表=原始日志.split('\n')
    输出=[]
    for 行 in 行列表:
        if 行.strip()=='':
            输出.append(行)
            continue
        记录=json.loads(行)
        数据=记录.get('data')
        if not isinstance(数据,dict):
            输出.append(行)
            continue
        触及=False
        if 选项.get('system') and 记录.get('type')=='system/message':
            消息=数据.get('message')
            if isinstance(消息,dict) and isinstance(消息.get('content'),list) and len(消息['content'])>0:
                块=消息['content'][0]
                if isinstance(块,dict) and isinstance(块.get('text'),str):
                    块['text']=系统令牌
                    触及=True
        if 选项.get('tools') and 记录.get('type')=='request/header':
            头=数据.get('header')
            if isinstance(头,dict) and 'tools' in 头:
                头['tools']=工具令牌
                触及=True
        输出.append(json.dumps(记录,ensure_ascii=False,separators=(',',':')) if 触及 else 行)
    return '\n'.join(输出)

def 擦除系统提示词(原始日志:str)->str:
    '用 {{system}} 替换每个 system/message 的渲染提示词文本'
    return 擦除模型请求内容(原始日志,{'system':True})

def 擦除工具模式(原始日志:str)->str:
    '用 {{tools}} 替换完整请求头快照中的工具 schema'
    return 擦除模型请求内容(原始日志,{'tools':True})

def 擦除模型请求主体(原始日志:str)->str:
    '用稳定令牌替换臃肿模型请求内容：system/message 提示词与请求头 tools'
    return 擦除模型请求内容(原始日志,{'system':True,'tools':True})

def 擦除请求头(原始日志:str)->str:
    '兼容旧名'
    return 擦除模型请求主体(原始日志)

def 擦除会话快照(原始日志:str)->str:
    '投影持久化会话日志同时标记化提示词文本与 schema 主体'
    已擦=擦除模型请求主体(原始日志)
    记录索引=0
    行列表=[]
    for 行 in 已擦.split('\n'):
        if 行.strip()=='':
            行列表.append(行)
            continue
        记录=json.loads(行)
        if 记录索引==0:
            记录索引+=1
            if 记录.get('type')!='session':
                raise 会话快照错误('会话快照必须以会话头开始')
            行列表.append(行)
            continue
        记录索引+=1
        省略信封(记录)
        归一化反馈时钟(记录)
        行列表.append(json.dumps(记录,ensure_ascii=False,separators=(',',':')))
    return '\n'.join(行列表)

def 归一化会话快照(原始日志:str,上下文:dict,选项:dict|None=None)->str:
    '为已提交 fixture 归一化并投影持久化会话 JSONL'
    return 重打包会话快照(擦除会话快照(归一化会话日志(原始日志,上下文,选项)))

def 是否有会话格式版本(原始日志:str)->bool:
    'fixture 是否声明已发布 Session 格式，因而参与迁移烧入'
    首行=next((行 for 行 in 原始日志.splitlines() if 行.strip()!=''),None)
    if 首行 is None:
        raise 会话快照错误('会话快照必须以会话头开始')
    头=json.loads(首行)
    if not isinstance(头,dict) or 头.get('type')!='session':
        raise 会话快照错误('会话快照必须以会话头开始')
    return 'version' in 头

def 归一化会话格式元数据(原始日志:str)->str:
    '仅为期望输出比较省略官方迁移后的制品头世代'
    行列表=[]
    for 行 in 原始日志.split('\n'):
        if 行.strip()=='':
            行列表.append(行)
            continue
        记录=json.loads(行)
        if 记录.get('type')!='session' or 'version' not in 记录:
            行列表.append(行)
            continue
        记录.pop('version',None)
        行列表.append(json.dumps(记录,ensure_ascii=False,separators=(',',':')))
    return '\n'.join(行列表)

def 归一化会话快照列表(原始日志列表:list,上下文:dict,选项:dict|None=None)->list:
    '用共享类型化身份脱敏归一化一个场景的主与子日志'
    if 选项 is None:
        选项={}
    当前=[]
    for 日志 in 原始日志列表:
        if 是否有会话格式版本(日志):
            当前.append(会话夹具工具.准备会话快照夹具供比较(日志))
        else:
            当前.append(日志)
    可比=[归一化会话格式元数据(日志) for 日志 in 当前]
    return [
        重打包会话快照(擦除会话快照(归一化会话日志(
            日志,{'sessionIds':[],'cwd':上下文['cwd'],**({'cwdAliases':上下文['cwdAliases']} if 'cwdAliases' in 上下文 else {})},
            {**选项,'identityMode':'preserve'},
        )))
        for 日志 in 脱敏会话快照标识(可比)
    ]
