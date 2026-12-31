'把新产出的会话日志与磁盘夹具对齐：消息身份、易变字段与打包成员时间'
from __future__ import annotations
lazy import json
lazy from ...内核.会话 import 表面查询工具
lazy from .归一化 import (
    提取快照溢出路径,归一化会话日志,
)
lazy from .套件断言 import 打包块行类型,UUID模式,断言相等
lazy from .套件快照 import 解析JSONL记录
lazy from .异常 import 会话快照错误

__all__=[
    '完整消息','表面事件消息','列出记录消息','规范JSON','唯一消息标识',
    '夹具消息标识替换','应用字面替换','应用夹具消息标识','稳定夹具消息标识',
    '列出打包纪元毫秒','展开逻辑记录','未知工具调用标识','刷新夹具替换',
    '保留夹具易变','保留打包成员时间','保留归一化易变','归一化刷新记录',
    '收集归一化字符串映射','构建归一化字符串映射','稳定刷新日志',
]

def 完整消息(值:object)->dict|None:
    '收窄为 fixture 保留的完整已识别消息形状'
    if not isinstance(值,dict):
        return None
    if not isinstance(值.get('id'),str) or not UUID模式.match(值['id']):
        return None
    if not isinstance(值.get('role'),str) or not isinstance(值.get('content'),list) or not isinstance(值.get('source'),dict):
        return None
    return 值

def 表面事件消息(记录:dict)->dict|None:
    '返回一个表面事件携带的完整已识别消息'
    类型=记录.get('type')
    if not isinstance(类型,str) or not 表面查询工具.是否可进表面类型(类型):
        return None
    数据=记录.get('data')
    if not isinstance(数据,dict):
        return None
    if 类型=='user/message':
        消息=数据
    elif 类型 in ('assistant/message','tool/result'):
        消息=数据.get('message')
    else:
        raise 会话快照错误(f'acp-snapshot：不支持的表面事件类型 "{类型}"')
    return 完整消息(消息)

def 列出记录消息(记录:dict)->list:
    '返回一个持久记录结构上拥有的完整消息身份'
    表面=表面事件消息(记录)
    if 表面 is not None:
        return [表面]
    if 记录.get('type')!='agent/inbox/spliced' or not isinstance(记录.get('data'),dict) or not isinstance(记录['data'].get('inserted'),list):
        return []
    结果=[]
    for 值 in 记录['data']['inserted']:
        消息=完整消息(值)
        if 消息 is not None:
            结果.append(消息)
    return 结果

def 规范JSON(值:object)->str:
    '按值而非插入顺序序列化'
    if isinstance(值,list):
        return '['+','.join(规范JSON(项) for 项 in 值)+']'
    if isinstance(值,dict):
        return '{'+','.join(f'{json.dumps(键,ensure_ascii=False)}:{规范JSON(值[键])}' for 键 in sorted(值))+'}'
    return json.dumps(值,ensure_ascii=False)

def 唯一消息标识(日志列表:list)->dict:
    '索引 ID 与指纹相互唯一的无身份消息值'
    指纹按标识={}
    标识按指纹={}
    for 日志 in 日志列表:
        for 记录 in 解析JSONL记录(日志):
            for 消息 in 列出记录消息(记录):
                标识=消息['id']
                无标识={键:值 for 键,值 in 消息.items() if 键!='id'}
                指纹=规范JSON(无标识)
                指纹按标识.setdefault(标识,set()).add(指纹)
                标识按指纹.setdefault(指纹,set()).add(标识)
    唯一={}
    for 标识,指纹集合 in 指纹按标识.items():
        if len(指纹集合)!=1:
            continue
        指纹=next(iter(指纹集合))
        if len(标识按指纹.get(指纹,()))!=1:
            continue
        唯一[指纹]=标识
    return 唯一

def 夹具消息标识替换(日志列表:list,夹具列表:list)->dict:
    '跨场景把这次产出的日志和磁盘夹具对齐，匹配没变过的完整消息'
    新产标识对照=唯一消息标识(日志列表)
    夹具标识对照=唯一消息标识(夹具列表)
    替换={}
    for 指纹,新标识 in 新产标识对照.items():
        if 指纹 not in 夹具标识对照 or 新标识==夹具标识对照[指纹]:
            continue
        旧标识=夹具标识对照[指纹]
        替换[新标识]=旧标识
    return 替换

def 应用字面替换(内容:str,替换列表:list)->str:
    '应用字面 fixture 替换，不改其他新产出的值'
    稳定=内容
    for 项 in 替换列表:
        稳定=稳定.replace(项['from'],项['to'])
    return 稳定

def 应用夹具消息标识(内容:str,替换:dict)->str:
    '仅重写已校验持久消息 ID 字段'
    行列表=[]
    for 行 in 内容.split('\n'):
        if 行.strip()=='':
            行列表.append(行)
            continue
        记录=json.loads(行)
        改=False
        for 消息 in 列出记录消息(记录):
            if 消息['id'] not in 替换:
                continue
            新=替换[消息['id']]
            消息['id']=新
            改=True
        行列表.append(json.dumps(记录,ensure_ascii=False,separators=(',',':')) if 改 else 行)
    return '\n'.join(行列表)

def 稳定夹具消息标识(日志列表:list,夹具列表:list)->list:
    '把已提交 UUID 带入这次产出的会话 fixture 里未变、无歧义的消息'
    替换=夹具消息标识替换(日志列表,夹具列表)
    return [应用夹具消息标识(日志,替换) for 日志 in 日志列表]

def 列出打包纪元毫秒(记录:dict)->list|None:
    '一个打包行的成员时间，或普通记录为 None'
    if 记录.get('type') not in 打包块行类型:
        return None
    数据=记录.get('data') or {}
    间隙=数据.get('dt') or []
    纪元毫秒列表=[记录.get('time0') or 0]
    for 间隙值 in 间隙:
        纪元毫秒列表.append(纪元毫秒列表[-1]+间隙值)
    return 纪元毫秒列表

def 展开逻辑记录(记录列表:list)->list:
    '展开打包计时信封，使刷新对齐跟随逻辑事件而非物理行'
    结果=[]
    for 记录 in 记录列表:
        纪元毫秒列表=列出打包纪元毫秒(记录)
        if 纪元毫秒列表 is None:
            结果.append(记录)
        else:
            for 时间 in 纪元毫秒列表:
                结果.append({'type':'assistant/chunk','time':时间})
    return 结果

def 未知工具调用标识(原始日志:str)->list:
    '找到结构化结果报告 UNKNOWN_TOOL 的工具调用'
    结果=[]
    for 记录 in 解析JSONL记录(原始日志):
        if 记录.get('type')!='tool/result':
            continue
        数据=记录.get('data')
        if not isinstance(数据,dict):
            continue
        错误=数据.get('error')
        if not isinstance(错误,dict) or 错误.get('code')!='UNKNOWN_TOOL':
            continue
        消息=数据.get('message')
        源=消息.get('source') if isinstance(消息,dict) else None
        调用=源.get('callId') if isinstance(源,dict) else None
        结果.append(调用 if isinstance(调用,str) else '<missing callId>')
    return 结果

def 刷新夹具替换(日志列表:list,夹具列表:list)->list:
    '为每日志会话 id、cwd 与溢出路径构建刷新回写替换'
    替换=[]
    for 索引,日志 in enumerate(日志列表):
        内容=日志['content'] if isinstance(日志,dict) and 'content' in 日志 else 日志
        新产记录行=解析JSONL记录(内容)
        夹具记录行=解析JSONL记录(夹具列表[索引] if 索引<len(夹具列表) else '')
        新产会话头=新产记录行[0] if 新产记录行 else None
        夹具会话头=夹具记录行[0] if 夹具记录行 else None
        for 字段 in ('id','cwd'):
            来源=None if 新产会话头 is None else 新产会话头.get(字段)
            目标=None if 夹具会话头 is None else 夹具会话头.get(字段)
            if isinstance(来源,str) and isinstance(目标,str) and 来源 and 来源!=目标:
                替换.append({'from':来源,'to':目标})
        新产溢出路径=提取快照溢出路径(内容)
        夹具溢出路径=提取快照溢出路径(夹具列表[索引] if 索引<len(夹具列表) else '')
        for 名,夹具溢出 in 夹具溢出路径.items():
            新产溢出=新产溢出路径.get(名)
            if 新产溢出 is not None and 新产溢出!=夹具溢出:
                替换.append({'from':新产溢出,'to':夹具溢出})
    return 替换

def 保留夹具易变(新产记录:dict,夹具记录:dict|None):
    '把夹具记录里的易变字段抄进这次的新产记录'
    if 夹具记录 is None or 夹具记录.get('type')!=新产记录.get('type'):
        return
    if 新产记录.get('type')=='session':
        for 字段 in ('id','createdAt','cwd','parentSession'):
            if 字段 in 新产记录 and 字段 in 夹具记录:
                新产记录[字段]=夹具记录[字段]
        return
    if 'time' in 新产记录 and 'time' in 夹具记录:
        新产记录['time']=夹具记录['time']
    if 新产记录.get('type')!='hook/result':
        return
    数据=新产记录.get('data')
    夹具数据=夹具记录.get('data')
    if isinstance(数据,dict) and isinstance(夹具数据,dict) and 'durationMs' in 数据 and 'durationMs' in 夹具数据:
        数据['durationMs']=夹具数据['durationMs']

def 保留打包成员时间(记录:dict,夹具成员列表:list):
    '把逻辑成员时间带入这次产出的打包行，同时不碰其片段数组'
    if 记录.get('type') not in 打包块行类型:
        return
    数据=记录.get('data')
    if not isinstance(数据,dict) or not isinstance(数据.get('dt'),list):
        return
    if not 夹具成员列表:
        return
    首时间=夹具成员列表[0].get('time')
    if not isinstance(首时间,int) or isinstance(首时间,bool):
        return
    记录['time0']=首时间
    if len(夹具成员列表)!=len(数据['dt'])+1:
        return
    纪元毫秒列表=[]
    for 成员 in 夹具成员列表:
        时间=成员.get('time')
        if not isinstance(时间,int) or isinstance(时间,bool):
            return
        纪元毫秒列表.append(时间)
    间隙=[纪元毫秒列表[索引+1]-纪元毫秒列表[索引] for 索引 in range(len(纪元毫秒列表)-1)]
    if any(not isinstance(间隙值,int) or isinstance(间隙值,bool) for 间隙值 in 间隙):
        return
    数据['dt']=间隙

def 保留归一化易变(新产节点:object,夹具节点:object,归一新产:object,归一夹具:object,字符串映射:dict)->object:
    '归一化之后和这次产出相同的叶子，改回夹具里的原文'
    if isinstance(新产节点,list) and isinstance(夹具节点,list) and isinstance(归一新产,list) and isinstance(归一夹具,list):
        if len(新产节点)!=len(夹具节点) or len(新产节点)!=len(归一新产) or len(新产节点)!=len(归一夹具):
            return 新产节点
        return [保留归一化易变(新产节点[索引],夹具节点[索引],归一新产[索引],归一夹具[索引],字符串映射) for 索引 in range(len(新产节点))]
    if isinstance(新产节点,dict) and isinstance(夹具节点,dict) and isinstance(归一新产,dict) and isinstance(归一夹具,dict):
        结果={}
        for 键,值 in 新产节点.items():
            if 键 in 夹具节点 and 键 in 归一新产 and 键 in 归一夹具:
                结果[键]=保留归一化易变(值,夹具节点[键],归一新产[键],归一夹具[键],字符串映射)
            else:
                结果[键]=值
        return 结果
    if isinstance(新产节点,str) and isinstance(夹具节点,str) and isinstance(归一新产,str) and 归一新产==归一夹具:
        键=json.dumps([归一新产,新产节点],ensure_ascii=False)
        return 夹具节点 if 字符串映射.get(键)==夹具节点 else 新产节点
    return 夹具节点 if 归一新产 is 归一夹具 or 归一新产==归一夹具 else 新产节点

def 归一化刷新记录(记录:dict,上下文:dict)->dict:
    '用 fixture 比较同一契约归一化一条对齐记录'
    return json.loads(归一化会话日志(json.dumps(记录,ensure_ascii=False)+'\n',上下文))

def 收集归一化字符串映射(新产节点:object,夹具节点:object,归一新产:object,归一夹具:object,排除字符串:set,正向:dict,反向:dict)->bool:
    '把归一化等价字符串替换加入双射'
    # 数组和对象按位往下走。长度对不齐时以新产节点为准
    if isinstance(新产节点,list) and isinstance(夹具节点,list) and isinstance(归一新产,list) and isinstance(归一夹具,list):
        if len(新产节点)!=len(夹具节点) or len(新产节点)!=len(归一新产) or len(新产节点)!=len(归一夹具):
            return True
        return all(收集归一化字符串映射(新产节点[索引],夹具节点[索引],归一新产[索引],归一夹具[索引],排除字符串,正向,反向) for 索引 in range(len(新产节点)))
    if isinstance(新产节点,dict) and isinstance(夹具节点,dict) and isinstance(归一新产,dict) and isinstance(归一夹具,dict):
        for 键,值 in 新产节点.items():
            if 键 not in 夹具节点 or 键 not in 归一新产 or 键 not in 归一夹具:
                continue
            if not 收集归一化字符串映射(值,夹具节点[键],归一新产[键],归一夹具[键],排除字符串,正向,反向):
                return False
        return True

    # 归一化后相同的字符串记入双向表。已有映射撞上就失败
    if (
        not isinstance(新产节点,str)
        or not isinstance(夹具节点,str)
        or not isinstance(归一新产,str)
        or 归一新产!=归一夹具
        or 新产节点==夹具节点
        or 新产节点 in 排除字符串
        or 夹具节点 in 排除字符串
    ):
        return True
    新产映射键=json.dumps([归一新产,新产节点],ensure_ascii=False)
    夹具映射键=json.dumps([归一新产,夹具节点],ensure_ascii=False)
    记下的夹具串=正向.get(新产映射键)
    记下的新产串=反向.get(夹具映射键)
    if (记下的夹具串 is not None and 记下的夹具串!=夹具节点) or (记下的新产串 is not None and 记下的新产串!=新产节点):
        return False
    正向[新产映射键]=夹具节点
    反向[夹具映射键]=新产节点
    return True

def 构建归一化字符串映射(记录列表:list,新产记录列表:list,夹具记录列表:list,新产日志上下文:dict,夹具日志上下文:dict)->dict|None:
    '为归一化等价字符串构建日志级双射'
    排除=set()
    for 记录 in [*新产记录列表,*夹具记录列表]:
        for 消息 in 列出记录消息(记录):
            排除.add(消息['id'])
    正向={}
    反向={}
    夹具游标=0
    for 记录索引,记录 in enumerate(记录列表):
        夹具记录=夹具记录列表[夹具游标] if 夹具游标<len(夹具记录列表) else None
        成员数=len(列出打包纪元毫秒(记录) or [None])
        if 记录.get('type')=='session/title' and (夹具记录 is None or 夹具记录.get('type')!='session/title'):
            continue
        if 成员数>1:
            夹具成员=夹具记录列表[夹具游标:夹具游标+成员数]
            if len(夹具成员)!=成员数 or any(成员.get('type')!='assistant/chunk' for 成员 in 夹具成员):
                return None
        else:
            if 夹具记录 is None or 夹具记录.get('type')!=记录.get('type'):
                return None
            if not 收集归一化字符串映射(
                记录,夹具记录,
                归一化刷新记录(新产记录列表[记录索引],新产日志上下文),
                归一化刷新记录(夹具记录,夹具日志上下文),
                排除,正向,反向,
            ):
                return None
        夹具游标+=成员数
    return 正向 if 夹具游标==len(夹具记录列表) else None

def 稳定刷新日志(新产日志:str,夹具日志:str,替换列表:list,新产日志上下文:dict)->str:
    '重写这次产出的回放日志，使重复刷新不搅动夹具里的易变字段'
    # 字面替换之后展开夹具的打包行，再按逻辑事件对齐
    新产记录列表=解析JSONL记录(新产日志)
    稳定=应用字面替换(新产日志,替换列表)
    夹具记录列表=展开逻辑记录(解析JSONL记录(夹具日志))
    记录列表=解析JSONL记录(稳定)
    from .套件断言 import 夹具上下文
    夹具日志上下文=夹具上下文(夹具日志)
    字符串映射=构建归一化字符串映射(记录列表,新产记录列表,夹具记录列表,新产日志上下文,夹具日志上下文)
    夹具游标=0
    先前事件时间=None
    for 索引 in range(len(记录列表)):
        记录=记录列表[索引]
        夹具记录=夹具记录列表[夹具游标] if 夹具游标<len(夹具记录列表) else None
        成员数=len(列出打包纪元毫秒(记录) or [None])
        插入标题=记录.get('type')=='session/title' and (夹具记录 is None or 夹具记录.get('type')!='session/title')

        # 多出来的标题沿用前一条事件的时间
        if 插入标题:
            if not isinstance(先前事件时间,int) or isinstance(先前事件时间,bool):
                raise 会话快照错误('acp-snapshot: 插入的标题前面没有事件时间')
            记录['time']=先前事件时间
        else:

            # 对齐上的记录把夹具里没变的时间和易变字段借回来
            if 字符串映射 is not None and 成员数==1 and 夹具记录 is not None and 夹具记录.get('type')==记录.get('type'):
                记录=保留归一化易变(
                    记录,夹具记录,
                    归一化刷新记录(新产记录列表[索引],新产日志上下文),
                    归一化刷新记录(夹具记录,夹具日志上下文),
                    字符串映射,
                )
                记录列表[索引]=记录
            保留打包成员时间(记录,夹具记录列表[夹具游标:夹具游标+成员数])
            保留夹具易变(记录,夹具记录)
            夹具游标+=成员数
        if isinstance(记录.get('time'),int) and not isinstance(记录.get('time'),bool):
            先前事件时间=记录['time']
    return '\n'.join(json.dumps(记录,ensure_ascii=False,separators=(',',':')) for 记录 in 记录列表)+'\n'
