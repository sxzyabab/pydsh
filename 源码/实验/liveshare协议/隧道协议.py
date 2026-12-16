'所有者宿主插件和它唯一的隧道工人之间的进程间帧，以及中继线路帧'
import json,re,datetime
from ...基础设施.通用工具 import 最大安全整数,是否有限json数字
from .查看者状态 import 查看者可达

__all__=[
    '查看者可达','协议版本','能力','查看者请求字段','发送帧','原始文本',
    '解析网关帧','解析中继帧','不支持帧拒绝','被拒命令的分享标识',
    '解析工人命令','解析工人事件','解析分享访问状态',
]

协议版本=1
能力=(
    'session-mode','fork','acl-subjects','expiry','owner-credential','scoped-rpc-response',
    'unsupported-frame-refusal','share-access-state','file-upload','actor-credential','direct-connection',
)
套接字打开=1
注册令牌=re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$',re.I)

def 是安全整数(候选):
    '有限整数且在安全范围内，拒绝布尔和负零'
    if isinstance(候选,bool) or not isinstance(候选,(int,float)):
        return False
    if isinstance(候选,float):
        if not 候选.is_integer() or not 是否有限json数字(候选):
            return False
    if isinstance(候选,int) and not 是否有限json数字(候选):
        return False
    return abs(int(候选))<=最大安全整数

def 是记录(候选):
    '普通对象。数组不是'
    return isinstance(候选,dict)

def 时间可解析(文本):
    '能被解析的 ISO 时间。空串不行'
    if not isinstance(文本,str) or 文本=='':
        return False
    带时区文本=文本[:-1]+'+00:00' if 文本.endswith('Z') else 文本
    try:
        datetime.datetime.fromisoformat(带时区文本)
        return True
    except ValueError:
        return False

def 查看者请求字段(体):
    '只为日志取出操作名和流标识。没有时用占位'
    if not isinstance(体,dict):
        return {'op':'unknown','streamId':'-'}
    操作=体['op'] if isinstance(体.get('op'),str) else 'unknown'
    流标识=str(体['id']) if isinstance(体.get('id'),(int,float)) and not isinstance(体.get('id'),bool) else '-'
    if not isinstance(体.get('id'),(int,float)) or isinstance(体.get('id'),bool):
        流标识='-'
    return {'op':操作,'streamId':流标识}

def 发送帧(套接字,帧):
    '套接字打开时发送一帧'
    if 套接字.readyState==套接字打开:
        套接字.send(json.dumps(帧,ensure_ascii=True,separators=(',',':')))

def 原始文本(数据):
    '把一帧完整消息解成 UTF-8 文本'
    if isinstance(数据,(list,tuple)):
        return b''.join(数据).decode('utf-8')
    if isinstance(数据,bytearray):
        return bytes(数据).decode('utf-8')
    if isinstance(数据,bytes):
        return 数据.decode('utf-8')
    if isinstance(数据,memoryview):
        return 数据.tobytes().decode('utf-8')
    return bytes(数据).decode('utf-8')

def 帧信封(候选):
    '已解码对象上的 id。不是接受的信封时没有'
    if not 是记录(候选) or not 是安全整数(候选.get('id')) or int(候选['id'])<=0:
        return None
    return {'value':候选,'id':int(候选['id'])}

def 解码帧信封(文本):
    '原始文本的 JSON 和请求 id'
    try:
        候选=json.loads(文本)
    except (TypeError,ValueError):
        return None
    return 帧信封(候选)

def 解析网关帧(文本):
    '解析一帧网关到中继的帧。未知或畸形则丢掉'
    信封=解码帧信封(文本)
    if 信封 is None:
        return None
    候选=信封['value']
    标识=信封['id']
    if 候选.get('type')=='share-rpc-res':
        if not 是安全整数(候选.get('status')) or int(候选['status'])<100 or int(候选['status'])>599:
            return None
        帧={'type':'share-rpc-res','id':标识,'status':int(候选['status'])}
        if 'body' in 候选 and 候选['body'] is not None:
            帧['body']=候选['body']
        elif 'body' in 候选 and 候选['body'] is None:
            帧['body']=候选['body']
        return 帧
    return None

def 是分享行动者(候选):
    '中继断言的行动者要有非空提供方、租户和主体'
    if not 是记录(候选):
        return False
    if not isinstance(候选.get('providerId'),str) or 候选['providerId']=='':
        return False
    if not isinstance(候选.get('tenantId'),str) or 候选['tenantId']=='':
        return False
    if not isinstance(候选.get('subjectId'),str) or 候选['subjectId']=='':
        return False
    if 'credential' in 候选 and not isinstance(候选['credential'],str):
        return False
    return True

def 是主体标识(候选):
    '非空字符串列表'
    return isinstance(候选,list) and all(isinstance(主体文本,str) and 主体文本!='' for 主体文本 in 候选)

def 解析分享访问状态(候选):
    '校验已提交的中继权威快照。任一权威字段非法则没有快照'
    #类型、版本、模式和主体列表先过
    if not 是记录(候选) or 候选.get('type')!='share-access-state':
        return None
    if not 是安全整数(候选.get('version')) or int(候选['version'])<0:
        return None
    if 候选.get('accessMode') not in ('open','selected'):
        return None
    if not 是主体标识(候选.get('allowedSubjectIds')):
        return None
    if 候选.get('sessionMode') not in ('view','write'):
        return None
    if 'allowsFork' in 候选 and not isinstance(候选['allowsFork'],bool):
        return None
    if 'allowsFileUpload' in 候选 and not isinstance(候选['allowsFileUpload'],bool):
        return None
    if 'expiresAt' in 候选 and not 时间可解析(候选['expiresAt']):
        return None
    #可选分叉和过期再装进快照
    帧={
        'type':'share-access-state',
        'version':int(候选['version']),
        'accessMode':候选['accessMode'],
        'allowedSubjectIds':list(候选['allowedSubjectIds']),
        'sessionMode':候选['sessionMode'],
        'allowsFileUpload':候选.get('allowsFileUpload') is True,
    }
    if 'allowsFork' in 候选 and 候选['allowsFork'] is not None:
        帧['allowsFork']=候选['allowsFork']
    if 'expiresAt' in 候选 and 候选['expiresAt'] is not None:
        帧['expiresAt']=候选['expiresAt']
    return 帧

def 解析中继对象(候选):
    '解析已经解码的中继到网关的对象'
    状态=解析分享访问状态(候选)
    if 状态 is not None:
        return 状态
    信封=帧信封(候选)
    if 信封 is None:
        return None
    帧=信封['value']
    标识=信封['id']
    if 帧.get('type')=='share-rpc':
        if 'body' not in 帧:
            return None
        if not 是分享行动者(帧.get('actor')):
            return None
        return {'type':'share-rpc','id':标识,'body':帧['body'],'actor':帧['actor']}
    if 帧.get('type')=='share-rpc-cancel':
        return {'type':'share-rpc-cancel','id':标识}
    return None

def 解析中继帧(文本):
    '解析一帧中继到网关的帧。未知或畸形则丢掉'
    try:
        候选=json.loads(文本)
    except (TypeError,ValueError):
        return None
    return 解析中继对象(候选)

def 不支持帧拒绝(文本):
    '本构建无法服务的帧要回答的拒绝。不是该回答的帧则没有'
    try:
        候选=json.loads(文本)
    except (TypeError,ValueError):
        return None
    if 解析中继对象(候选) is not None:
        return None
    信封=帧信封(候选)
    if 信封 is None:
        return None
    类型=信封['value'].get('type')
    if 类型=='share-rpc':
        return {'type':'share-rpc-res','id':信封['id'],'status':400,'body':{'error':'invalid-request'}}
    if 类型 in ('share-rpc-res','share-rpc-cancel'):
        return None
    if not isinstance(类型,str) or 类型=='':
        return None
    return {'type':'share-rpc-res','id':信封['id'],'status':501,'body':{'error':'unsupported-frame'}}

def 被拒命令的分享标识(候选):
    '被拒绝的进程间命令点名的分享'
    if not 是记录(候选):
        return None
    if isinstance(候选.get('shareId'),str) and 候选['shareId']!='':
        return 候选['shareId']
    分享=候选.get('share')
    if 是记录(分享) and isinstance(分享.get('shareId'),str) and 分享['shareId']!='':
        return 分享['shareId']
    return None

def 是注册令牌(候选):
    '监督者签发的 UUID'
    return isinstance(候选,str) and 注册令牌.fullmatch(候选) is not None

def 是注册身份(候选):
    '注册令牌加非空分享标识'
    return 是记录(候选) and 是注册令牌(候选.get('registrationToken')) and isinstance(候选.get('shareId'),str) and 候选['shareId']!=''

def 是请求身份(候选):
    '注册身份再加非空请求令牌和正的安全整数 id'
    return 是注册身份(候选) and isinstance(候选.get('token'),str) and 候选['token']!='' and 是安全整数(候选.get('id')) and int(候选['id'])>0

def 是分享规格(候选):
    '所有者要求工人携带的分享规格'
    if not 是记录(候选):
        return False
    模式=候选.get('sessionMode')
    if not isinstance(候选.get('shareId'),str) or 候选['shareId']=='':
        return False
    if not isinstance(候选.get('sessionId'),str) or not isinstance(候选.get('sessionTitle'),str):
        return False
    if 候选.get('accessMode') not in ('open','selected'):
        return False
    if not isinstance(候选.get('relay'),str) or not isinstance(候选.get('gatewayToken'),str) or not isinstance(候选.get('ownerDisplayName'),str):
        return False
    for 字段名 in ('ownerProviderId','ownerTenantId','dshVersion','ownerInstanceId','ownerCredential'):
        if 字段名 in 候选 and not isinstance(候选[字段名],str):
            return False
    if 'allowsFork' in 候选 and not isinstance(候选['allowsFork'],bool):
        return False
    if 'sessionMode' in 候选 and 模式 not in ('view','write'):
        return False
    if 'allowsFileUpload' in 候选 and not isinstance(候选['allowsFileUpload'],bool):
        return False
    if 'connection' in 候选 and not (是记录(候选['connection']) and 候选['connection'].get('mode') in ('relay','direct')):
        return False
    if not 是主体标识(候选.get('allowedSubjectIds')):
        return False
    if 'expiresAt' in 候选 and not 时间可解析(候选['expiresAt']):
        return False
    return True

def 解析工人命令(候选):
    '解析宿主到工人的进程间命令。未知或畸形则丢掉'
    if not 是记录(候选):
        return None
    类型=候选.get('type')
    #关机和摘分享
    if 类型=='shutdown':
        return {'type':'shutdown'}
    if 类型=='remove-share':
        if isinstance(候选.get('shareId'),str) and 候选['shareId']!='':
            return {'type':'remove-share','shareId':候选['shareId']}
        return None
    #登记分享；没写连接方式就当中继
    if 类型=='add-share':
        if not 是注册令牌(候选.get('registrationToken')) or not 是分享规格(候选.get('share')):
            return None
        分享=dict(候选['share'])
        if 分享.get('connection') is None:
            分享['connection']={'mode':'relay'}
        return {'type':'add-share','registrationToken':候选['registrationToken'],'share':分享}
    #带请求身份的 RPC 应答
    if 类型=='share-rpc-response':
        if not 是请求身份(候选) or not 是安全整数(候选.get('status')) or int(候选['status'])<100 or int(候选['status'])>599:
            return None
        帧={
            'type':'share-rpc-response',
            'registrationToken':候选['registrationToken'],
            'token':候选['token'],
            'id':int(候选['id']),
            'shareId':候选['shareId'],
            'status':int(候选['status']),
        }
        if 'body' in 候选:
            帧['body']=候选['body']
        return 帧
    return None

def 解析工人事件(候选):
    '解析工人到宿主的进程间事件。未知或畸形则丢掉'
    if not 是记录(候选):
        return None
    类型=候选.get('type')
    #就绪、连接和关闭
    if 类型=='ready':
        return {'type':'ready'}
    if 类型 in ('share-connected','share-closed'):
        if not 是注册身份(候选):
            return None
        return {'type':类型,'registrationToken':候选['registrationToken'],'shareId':候选['shareId']}
    #访问状态和错误都要带注册身份
    if 类型=='share-access-state':
        状态=解析分享访问状态(候选)
        if 状态 is None or not 是注册身份(候选):
            return None
        状态['registrationToken']=候选['registrationToken']
        状态['shareId']=候选['shareId']
        return 状态
    if 类型=='share-error':
        if not 是注册身份(候选) or not isinstance(候选.get('message'),str):
            return None
        return {'type':'share-error','registrationToken':候选['registrationToken'],'shareId':候选['shareId'],'message':候选['message']}
    #取消和请求都要带请求身份
    if 类型=='share-rpc-cancel':
        if not 是请求身份(候选):
            return None
        return {'type':'share-rpc-cancel','registrationToken':候选['registrationToken'],'token':候选['token'],'id':int(候选['id']),'shareId':候选['shareId']}
    if 类型=='share-rpc-request':
        if not 是请求身份(候选) or 'body' not in 候选 or not 是分享行动者(候选.get('actor')):
            return None
        return {
            'type':'share-rpc-request',
            'registrationToken':候选['registrationToken'],
            'token':候选['token'],
            'id':int(候选['id']),
            'shareId':候选['shareId'],
            'body':候选['body'],
            'actor':候选['actor'],
        }
    return None
