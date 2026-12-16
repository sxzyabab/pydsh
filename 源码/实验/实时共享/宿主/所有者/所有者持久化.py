'所有者状态文件：保存的中继地址、要恢复的分享，以及还欠中继的删除'
import json
import os
import secrets
import threading
from urllib.parse import quote
from .....工具.原子写入 import 原子写文件
from ..线路json import 编码base64网址,是记录
from ..隧道与中继.中继地址 import 规范化中继地址
__all__=['读取所有者状态','写入所有者状态','转换存储访问模式']

写锁表={}
表锁=threading.Lock()
组件安全="-_.!~*'()"

def 获取文件写锁(文件):
    '同一文件的写入串起来，后拿到锁的内容后落地'
    with 表锁:
        锁=写锁表.get(文件)
        if 锁 is None:
            锁=threading.Lock()
            写锁表[文件]=锁
        return 锁

def 生成新实例标识():
    '第一次使用时签发，之后留在状态文件里'
    return 编码base64网址(secrets.token_bytes(9))

def 转换存储访问模式(模式):
    '旧的 approval 拼写读成 selected'
    if 模式=='approval':
        return 'selected'
    return 模式

def 是选择(候选):
    '一条访问控制选择'
    return 是记录(候选) and isinstance(候选.get('providerId'),str) and 候选['providerId']!='' and isinstance(候选.get('tenantId'),str) and 候选['tenantId']!='' and isinstance(候选.get('subjectId'),str) and 候选['subjectId']!='' and isinstance(候选.get('identityKey'),str) and 候选['identityKey']!=''

def 是访问摘要(候选):
    '状态文件里的访问摘要。approval 仍算一种存储模式'
    if not 是记录(候选):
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

def 是能力组(候选):
    '插件名和非空字符串端点列表。名字本身不在这里对活声明'
    if not 是记录(候选) or not isinstance(候选.get('plugin'),str) or 候选['plugin']=='':
        return False
    if not isinstance(候选.get('readable'),list) or not all(isinstance(成员,str) for 成员 in 候选['readable']):
        return False
    return isinstance(候选.get('writable'),list) and all(isinstance(成员,str) for 成员 in 候选['writable'])

def 是持久分享(候选):
    '能恢复的一条分享'
    if not 是记录(候选):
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

def 是待删除(候选):
    '还欠中继的一行'
    return 是记录(候选) and isinstance(候选.get('relay'),str) and 候选['relay']!='' and isinstance(候选.get('shareId'),str) and 候选['shareId']!='' and isinstance(候选.get('gatewayToken'),str) and 候选['gatewayToken']!=''

def 规范化持久中继(候选,文件):
    '缺席可以。写了就必须是能规范化的地址'
    if 候选 is None:
        return None
    if not isinstance(候选,str) or 候选=='':
        raise RuntimeError('liveshare-share-host：所有者状态文件无效 '+文件)
    return 规范化中继地址(候选)

def 读取所有者状态(文件):
    '文件不在时给出空状态和新的实例标识'
    #文件不在就是还没分享过
    if not os.path.exists(文件):
        return {'instanceId':生成新实例标识(),'shares':{},'pendingRemovals':{}}

    #读不懂或不是这份文档就拒绝
    try:
        with open(文件,'r',encoding='utf-8') as 句柄:
            解析=json.load(句柄)
    except (OSError,ValueError) as 错误:
        raise RuntimeError('liveshare-share-host：所有者状态文件无效 '+文件) from 错误
    if not 是记录(解析) or not isinstance(解析.get('shares'),list):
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
        地址=规范化中继地址(候选['relay'])
        记录={
            'shareId':候选['shareId'],
            'sessionId':候选['sessionId'],
            'sessionTitle':候选['sessionTitle'],
            'accessMode':转换存储访问模式(候选['accessMode']),
            'link':地址+'/?shareId='+quote(候选['shareId'],safe=组件安全),
            'relay':地址,
            'gatewayToken':候选['gatewayToken'],
            'allowedSubjectIds':list(候选['allowedSubjectIds']),
            'revision':1,
            'createdAt':候选['createdAt'],
            'sessionMode':'write' if 候选.get('sessionMode')=='write' else 'view',
            'allowsFork':候选.get('allowsFork') is True,
            'online':False,
        }
        if isinstance(候选.get('access'),dict):
            访问=dict(候选['access'])
            访问['mode']=转换存储访问模式(访问['mode'])
            记录['access']=访问
        if isinstance(候选.get('expiresAt'),str):
            记录['expiresAt']=候选['expiresAt']
        if isinstance(候选.get('viewerCapabilities'),list):
            记录['viewerCapabilities']=候选['viewerCapabilities']
        分享表[候选['shareId']]=记录

    #欠中继的删除。地址能规范化才留下
    待删除={}
    持久删除=解析.get('pendingRemovals')
    for 候选 in 持久删除 if isinstance(持久删除,list) else []:
        if not 是待删除(候选):
            raise RuntimeError('liveshare-share-host：所有者状态文件无效 '+文件)
        待删除[候选['shareId']]={'relay':规范化中继地址(候选['relay']),'shareId':候选['shareId'],'gatewayToken':候选['gatewayToken']}
    结果={'instanceId':实例,'shares':分享表,'pendingRemovals':待删除}
    if 中继 is not None:
        结果['relayUrl']=中继
    return 结果

def 写入所有者状态(文件,中继地址,实例标识,分享表,待删除):
    '同一文件串行写。这一次写完才返回，失败原样抛出'
    #按文件字段收分享
    持久=[]
    for 分享 in 分享表.values():
        一项={
            'shareId':分享['shareId'],
            'sessionId':分享['sessionId'],
            'sessionTitle':分享['sessionTitle'],
            'accessMode':分享['accessMode'],
            'relay':分享['relay'],
            'gatewayToken':分享['gatewayToken'],
            'allowedSubjectIds':list(分享['allowedSubjectIds']),
            'createdAt':分享['createdAt'],
            'sessionMode':分享['sessionMode'],
        }
        if 'access' in 分享 and 分享['access'] is not None:
            一项['access']=分享['access']
        if 'expiresAt' in 分享 and 分享['expiresAt'] is not None:
            一项['expiresAt']=分享['expiresAt']
        if 分享.get('allowsFork'):
            一项['allowsFork']=True
        if 'viewerCapabilities' in 分享 and 分享['viewerCapabilities'] is not None:
            一项['viewerCapabilities']=分享['viewerCapabilities']
        持久.append(一项)

    #同一文件串行原子写
    删除行=[{'relay':删除项['relay'],'shareId':删除项['shareId'],'gatewayToken':删除项['gatewayToken']} for 删除项 in 待删除.values()]
    文档={'instanceId':实例标识,'shares':持久}
    if 中继地址 is not None:
        文档['relayUrl']=中继地址
    if len(删除行)>0:
        文档['pendingRemovals']=删除行
    内容=json.dumps(文档,ensure_ascii=False,indent=2)
    with 获取文件写锁(文件):
        原子写文件(文件,内容,{'mode':0o600,'dirMode':0o700})
