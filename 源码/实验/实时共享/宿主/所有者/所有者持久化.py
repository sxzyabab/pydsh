'所有者状态文件：保存的中继地址、要恢复的分享，以及还欠中继的删除'
from __future__ import annotations
lazy import json
lazy import os
lazy import secrets
lazy import threading
lazy from urllib.parse import quote
lazy from .....工具.原子写入 import 原子替换工具
lazy from ..线路json import 线路json工具
lazy from ..隧道与中继.中继地址 import 中继地址工具
lazy from ..隧道与中继.中继权威 import 分享访问摘要,访问选择
__all__=['持久分享','待删除分享','所有者状态','分享访问摘要','访问选择','读取所有者状态','写入所有者状态','转换存储访问模式']

class 待删除分享:
    '还欠中继的一行删除'
    def __init__(自身,中继:str,分享标识:str,网关令牌:str):
        '三样都要齐才能再删一次'
        自身.中继=中继
        自身.分享标识=分享标识
        自身.网关令牌=网关令牌

class 所有者状态:
    '状态文件读出来的实例标识、分享表和待删除表'
    def __init__(自身,实例标识:str,分享表:dict,待删除:dict,中继地址:str|None=None):
        '中继地址缺席时留空'
        自身.实例标识=实例标识
        自身.分享表=分享表
        自身.待删除=待删除
        自身.中继地址=中继地址

class 持久分享:
    '一份还在所有者手里的分享。在线与修订会改，所以不是冻结值'
    def __init__(自身,分享标识:str,会话标识:str,会话标题:str,访问模式:str,链接:str,中继:str,网关令牌:str,允许主体:list,修订:int,创建于:str,允许分叉:bool,会话模式:str,在线:bool,访问:object=None,到期:str|None=None,查看者能力:list|None=None):
        '字段与状态文件一一对应。访问、到期、能力缺席时留空'
        自身.分享标识=分享标识
        自身.会话标识=会话标识
        自身.会话标题=会话标题
        自身.访问模式=访问模式
        自身.链接=链接
        自身.中继=中继
        自身.网关令牌=网关令牌
        自身.允许主体=允许主体
        自身.修订=修订
        自身.创建于=创建于
        自身.允许分叉=允许分叉
        自身.会话模式=会话模式
        自身.在线=在线
        自身.访问=访问
        自身.到期=到期
        自身.查看者能力=查看者能力

    def 复制(自身)->持久分享:
        '改字段前先拷一份，失败时还能把旧记录放回去'
        return 持久分享(
            自身.分享标识,自身.会话标识,自身.会话标题,自身.访问模式,自身.链接,自身.中继,自身.网关令牌,
            list(自身.允许主体),自身.修订,自身.创建于,自身.允许分叉,自身.会话模式,自身.在线,
            None if 自身.访问 is None else 自身.访问.复制(),自身.到期,
            None if 自身.查看者能力 is None else list(自身.查看者能力),
        )

写锁表={}
表锁=threading.Lock()
组件安全="-_.!~*'()"

def 获取文件写锁(文件:str)->object:
    '同一文件的写入串起来，后拿到锁的内容后落地'
    with 表锁:
        锁=写锁表.get(文件)
        if 锁 is None:
            锁=threading.Lock()
            写锁表[文件]=锁
        return 锁

def 生成新实例标识()->str:
    '第一次使用时签发，之后留在状态文件里'
    return 线路json工具.编码base64网址(secrets.token_bytes(9))

def 转换存储访问模式(模式:str)->str:
    '旧的 approval 拼写读成 selected'
    if 模式=='approval':
        return 'selected'
    return 模式

def 是选择(候选:object)->bool:
    '一条访问控制选择'
    return 线路json工具.是记录(候选) and isinstance(候选.get('providerId'),str) and 候选['providerId']!='' and isinstance(候选.get('tenantId'),str) and 候选['tenantId']!='' and isinstance(候选.get('subjectId'),str) and 候选['subjectId']!='' and isinstance(候选.get('identityKey'),str) and 候选['identityKey']!=''

def 是访问摘要(候选:object)->bool:
    '状态文件里的访问摘要。approval 仍算一种存储模式'
    if not 线路json工具.是记录(候选):
        return False
    if 候选.get('mode') not in ('open','selected','approval'):
        return False
    if not isinstance(候选.get('selected'),list) or not all(是选择(成员) for 成员 in 候选['selected']):
        return False
    if not isinstance(候选.get('deploymentAllowedSubjectIds'),list) or not all(isinstance(成员,str) for 成员 in 候选['deploymentAllowedSubjectIds']):
        return False
    if not isinstance(候选.get('shareAllowedSubjectIds'),list) or not all(isinstance(成员,str) for 成员 in 候选['shareAllowedSubjectIds']):
        return False
    return isinstance(候选.get('broadenedByDeploymentSubjects'),bool) and 候选.get('identityKeyAcl') is True

def 是能力组(候选:object)->bool:
    '插件名和非空字符串端点列表。名字本身不在这里对活声明'
    if not 线路json工具.是记录(候选) or not isinstance(候选.get('plugin'),str) or 候选['plugin']=='':
        return False
    if not isinstance(候选.get('readable'),list) or not all(isinstance(成员,str) for 成员 in 候选['readable']):
        return False
    return isinstance(候选.get('writable'),list) and all(isinstance(成员,str) for 成员 in 候选['writable'])

def 是持久分享(候选:object)->bool:
    '能恢复的一条分享'
    if not 线路json工具.是记录(候选):
        return False
    if not isinstance(候选.get('shareId'),str) or 候选['shareId']=='' or not isinstance(候选.get('sessionId'),str) or not isinstance(候选.get('sessionTitle'),str):
        return False
    if 候选.get('accessMode') not in ('open','selected','approval'):
        return False
    if not isinstance(候选.get('relay'),str) or 候选['relay']=='' or not isinstance(候选.get('gatewayToken'),str) or 候选['gatewayToken']=='':
        return False
    if not isinstance(候选.get('allowedSubjectIds'),list) or not all(isinstance(成员,str) for 成员 in 候选['allowedSubjectIds']):
        return False
    if 'access' in 候选 and not 是访问摘要(候选['access']):
        return False
    if not isinstance(候选.get('createdAt'),str):
        return False
    if 'expiresAt' in 候选 and not isinstance(候选['expiresAt'],str):
        return False
    if 'allowsFork' in 候选 and not isinstance(候选['allowsFork'],bool):
        return False
    if 'viewerCapabilities' in 候选:
        if not isinstance(候选['viewerCapabilities'],list) or not all(是能力组(成员) for 成员 in 候选['viewerCapabilities']):
            return False
    if 'sessionMode' in 候选 and 候选['sessionMode'] not in ('view','write'):
        return False
    return True

def 是待删除(候选:object)->bool:
    '还欠中继的一行'
    return 线路json工具.是记录(候选) and isinstance(候选.get('relay'),str) and 候选['relay']!='' and isinstance(候选.get('shareId'),str) and 候选['shareId']!='' and isinstance(候选.get('gatewayToken'),str) and 候选['gatewayToken']!=''

def 规范化持久中继(候选:object,文件:str)->str|None:
    '缺席可以。写了就必须是能规范化的地址'
    if 候选 is None:
        return None
    if not isinstance(候选,str) or 候选=='':
        raise RuntimeError('liveshare-share-host：所有者状态文件无效 '+文件)
    return 中继地址工具.规范化中继地址(候选)

def 读取所有者状态(文件:str)->所有者状态:
    '文件不在时给出空状态和新的实例标识'
    #文件不在就是还没分享过
    if not os.path.exists(文件):
        return 所有者状态(生成新实例标识(),{},{})

    #读不懂或不是这份文档就拒绝
    try:
        with open(文件,'r',encoding='utf-8') as 句柄:
            解析=json.load(句柄)
    except (OSError,ValueError) as 错误:
        raise RuntimeError('liveshare-share-host：所有者状态文件无效 '+文件) from 错误
    if not 线路json工具.是记录(解析) or not isinstance(解析.get('shares'),list):
        raise RuntimeError('liveshare-share-host：所有者状态文件无效 '+文件)
    中继=规范化持久中继(解析.get('relayUrl'),文件)
    实例=解析.get('instanceId')
    if not isinstance(实例,str) or 实例=='':
        实例=生成新实例标识()

    #逐条恢复分享。坏的一条就整份拒绝
    分享表={}
    for 候选 in 解析['shares']:
        if not 是持久分享(候选):
            raise RuntimeError('liveshare-share-host：所有者状态文件无效 '+文件)
        地址=中继地址工具.规范化中继地址(候选['relay'])
        访问=None
        if isinstance(候选.get('access'),dict):
            访问=分享访问摘要.从原始(候选['access'])
        记录=持久分享(
            候选['shareId'],候选['sessionId'],候选['sessionTitle'],
            转换存储访问模式(候选['accessMode']),
            地址+'/?shareId='+quote(候选['shareId'],safe=组件安全),
            地址,候选['gatewayToken'],list(候选['allowedSubjectIds']),1,候选['createdAt'],
            候选.get('allowsFork') is True,
            'write' if 候选.get('sessionMode')=='write' else 'view',
            False,访问,
            候选['expiresAt'] if isinstance(候选.get('expiresAt'),str) else None,
            候选['viewerCapabilities'] if isinstance(候选.get('viewerCapabilities'),list) else None,
        )
        分享表[候选['shareId']]=记录

    #欠中继的删除。地址能规范化才留下
    待删除={}
    持久删除=解析.get('pendingRemovals')
    for 候选 in 持久删除 if isinstance(持久删除,list) else []:
        if not 是待删除(候选):
            raise RuntimeError('liveshare-share-host：所有者状态文件无效 '+文件)
        待删除[候选['shareId']]=待删除分享(中继地址工具.规范化中继地址(候选['relay']),候选['shareId'],候选['gatewayToken'])
    return 所有者状态(实例,分享表,待删除,中继)

def 写入所有者状态(文件:str,中继地址:str|None,实例标识:str,分享表:dict,待删除:dict):
    '同一文件串行写。这一次写完才返回，失败原样抛出'
    #按文件字段收分享
    持久=[]
    for 分享 in 分享表.values():
        一项={
            'shareId':分享.分享标识,
            'sessionId':分享.会话标识,
            'sessionTitle':分享.会话标题,
            'accessMode':分享.访问模式,
            'relay':分享.中继,
            'gatewayToken':分享.网关令牌,
            'allowedSubjectIds':list(分享.允许主体),
            'createdAt':分享.创建于,
            'sessionMode':分享.会话模式,
        }
        if 分享.访问 is not None:
            一项['access']=分享.访问.转字典()
        if 分享.到期 is not None:
            一项['expiresAt']=分享.到期
        if 分享.允许分叉:
            一项['allowsFork']=True
        if 分享.查看者能力 is not None:
            一项['viewerCapabilities']=分享.查看者能力
        持久.append(一项)

    #同一文件串行原子写
    删除行=[{'relay':删除项.中继,'shareId':删除项.分享标识,'gatewayToken':删除项.网关令牌} for 删除项 in 待删除.values()]
    文档={'instanceId':实例标识,'shares':持久}
    if 中继地址 is not None:
        文档['relayUrl']=中继地址
    if len(删除行)>0:
        文档['pendingRemovals']=删除行
    内容=json.dumps(文档,ensure_ascii=False,indent=2)
    with 获取文件写锁(文件):
        原子替换工具.原子写文件(文件,内容)
