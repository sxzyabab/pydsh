'中继对一份分享的访问陈述，以及采纳它的读取'
import json
import urllib.request
from urllib.parse import urlencode,urlsplit,urlunsplit
from .....基础设施.通用工具 import 当前毫秒
from ....liveshare协议 import 身份键,键到身份,解析分享访问状态
from ..分叉.分叉策略 import 判断已过期
from ..线路json import 是记录
__all__=['请求者仍准入','授予主体的身份','创建中继权威']

def 请求者仍准入(分享,请求者):
    '空名单的 open 分享放行整个组织。否则主体标识或身份键在名单里'
    名单=分享['allowedSubjectIds']
    if len(名单)==0:
        return 分享['accessMode']=='open'
    return 请求者['subjectId'] in 名单 or 身份键(请求者) in 名单

def 同样字符串集(左侧,右侧):
    '两边成员一样，不管顺序'
    if len(左侧)!=len(右侧):
        return False
    左侧集=set(左侧)
    return all(成员 in 左侧集 for 成员 in 右侧)

def 授予主体的身份(主体标识,所有者身份):
    '能从键解析就用键。否则用本机身份的提供方和租户配上这个主体'
    解析=键到身份(主体标识)
    if 解析 is not None:
        return 解析
    if 所有者身份 is None:
        return None
    return {'providerId':所有者身份['providerId'],'tenantId':所有者身份['tenantId'],'subjectId':主体标识}

def 访问摘要(分享,名单,部署主体,所有者身份):
    '按中继陈述的主体重写这份分享的访问摘要'
    选中主体={}
    原选=分享['access']['selected'] if isinstance(分享.get('access'),dict) else []
    for 原主体 in 原选:
        if 原主体['identityKey'] in 名单:
            选中主体[原主体['identityKey']]=原主体
    for 主体键 in 名单:
        身份=键到身份(主体键)
        if 身份 is not None:
            一项=dict(身份)
            一项['identityKey']=主体键
            选中主体[主体键]=一项
            continue
        if 主体键 in 部署主体:
            continue
        回落=授予主体的身份(主体键,所有者身份)
        if 回落 is not None:
            回落键=身份键(回落)
            一项=dict(回落)
            一项['identityKey']=回落键
            选中主体[回落键]=一项
    return {
        'mode':分享['accessMode'],
        'selected':list(选中主体.values()),
        'deploymentAllowedSubjectIds':list(部署主体),
        'shareAllowedSubjectIds':list(名单),
        'broadenedByDeploymentSubjects':any(主体 in 名单 for 主体 in 部署主体),
        'identityKeyAcl':True,
    }

def 中继请求(默认中继,分享):
    '读 __liveshare/requests。连不上就 502'
    分段=urlsplit(默认中继+'/__liveshare/requests')
    网址=urlunsplit((分段.scheme,分段.netloc,分段.path,urlencode([('shareId',分享['shareId'])]),''))
    try:
        要求=urllib.request.Request(网址,headers={'authorization':'Bearer '+分享['gatewayToken']})
        with urllib.request.urlopen(要求,timeout=5) as 应答:
            文本=应答.read().decode('utf-8')
            return {'ok':200<=应答.status<300,'status':应答.status,'text':文本}
    except Exception:
        return {'ok':False,'status':502,'text':json.dumps({'error':'relay-unavailable'})}

def 读权威快照(默认中继,分享):
    '应答里的 share-access-state。读不到就不可用'
    try:
        应答=中继请求(默认中继,分享)
        if not 应答['ok']:
            return {'ok':False}
        数据=json.loads(应答['text'])
        if not 是记录(数据):
            return {'ok':False}
        帧=dict(数据)
        帧['type']='share-access-state'
        状态=解析分享访问状态(帧)
        结果={'ok':True}
        if 状态 is not None:
            结果['accessState']=状态
        return 结果
    except Exception:
        return {'ok':False}

def 创建中继权威(依赖):
    '持有每个分享最后一帧，并用世代挡住过期的读取'
    权威={}
    世代={}

    def 世代号(分享标识):
        return 世代.get(分享标识,0)

    def 查看者准入(分享标识,查看者):
        状态=权威.get(分享标识)
        return (not 依赖['disposed']()) and 状态 is not None and not 判断已过期(状态.get('expiresAt'),当前毫秒()) and 请求者仍准入(状态,查看者)

    def 忘记中继访问(分享标识):
        权威.pop(分享标识,None)
        依赖['accessChanged']()

    def 作废中继访问(分享标识):
        世代[分享标识]=世代号(分享标识)+1
        权威.pop(分享标识,None)
        依赖['viewerRead']().关闭分享(分享标识)
        依赖['accessChanged']()

    def 采纳中继访问(分享标识,状态):
        '只采纳更新的帧。中继没说分叉开关时留下所有者自己的决定'
        #已拆掉，或这帧不比手里的新，就丢掉
        if 依赖['disposed']():
            return
        先前=权威.get(分享标识)
        if 先前 is not None and 先前['version']>=状态['version']:
            return
        权威[分享标识]=状态
        分享=依赖['ownerShares'].get(分享标识)
        if 分享 is None:
            return

        #按这帧改访问。分叉开关没说就留着
        下一分叉=分享['allowsFork'] if 'allowsFork' not in 状态 or 状态['allowsFork'] is None else 状态['allowsFork']
        下一=dict(分享)
        下一.pop('expiresAt',None)
        下一['accessMode']=状态['accessMode']
        下一['allowedSubjectIds']=list(状态['allowedSubjectIds'])
        下一['allowsFork']=下一分叉
        改过=dict(分享)
        改过['accessMode']=状态['accessMode']
        下一['access']=访问摘要(改过,状态['allowedSubjectIds'],依赖['allowedSubjectIds'],依赖['ownerIdentity'])
        下一['revision']=分享['revision']+1
        if 状态.get('expiresAt') is not None:
            下一['expiresAt']=状态['expiresAt']

        #档位、名单或到期变了就复检，并关掉孩子的流
        依赖['ownerShares'][分享标识]=下一
        依赖['scheduleShareExpiry'](下一)
        if 先前 is not None and (
            先前.get('sessionMode')!=状态.get('sessionMode')
            or 先前.get('allowsFork')!=下一分叉
            or 先前.get('accessMode')!=状态['accessMode']
            or not 同样字符串集(先前['allowedSubjectIds'],状态['allowedSubjectIds'])
            or 先前.get('expiresAt')!=状态.get('expiresAt')
        ):
            依赖['viewerRead']().复检准入(分享标识)
            for 孩子 in 依赖['forks'].列出分享(分享标识):
                if not 查看者准入(分享标识,孩子.creator) or 状态.get('allowsFork') is not True:
                    依赖['viewerRead']().关闭查看者流(分享标识,孩子.creator)
            依赖['reconcileSourceAccess'](分享['sessionId'])
        依赖['accessChanged']()

    def 读中继权威(分享):
        '读完再对世代和令牌。对不上或没有快照就作废'
        当时世代=世代号(分享['shareId'])
        快照=读权威快照(分享['relay'],分享)
        当前=依赖['ownerShares'].get(分享['shareId'])
        if 依赖['disposed']() or 当时世代!=世代号(分享['shareId']) or 当前 is None or 当前.get('gatewayToken')!=分享['gatewayToken'] or 当前.get('relay')!=分享['relay']:
            return {'ok':False}
        if not 快照['ok'] or 'accessState' not in 快照:
            作废中继访问(分享['shareId'])
            return {'ok':False}
        采纳中继访问(分享['shareId'],快照['accessState'])
        return 快照

    def 刷新中继访问(分享标识):
        '入口处刷新。读不到就抛'
        分享=依赖['ownerShares'].get(分享标识)
        if 依赖['disposed']() or 分享 is None:
            raise RuntimeError('share-not-found')
        if not 读中继权威(分享)['ok']:
            raise RuntimeError('中继访问状态不可用')

    def 可驱动档位(分享标识):
        '取本机记录和中继报告里更窄的那个。过期或还没报告就不能驱动'
        分享=依赖['ownerShares'].get(分享标识)
        if 依赖['disposed']() or 分享 is None or 判断已过期(分享.get('expiresAt'),当前毫秒()):
            return None
        报告=None if 分享标识 not in 权威 else 权威[分享标识].get('sessionMode')
        if 报告 is None:
            return None
        if 报告=='write' and 分享['sessionMode']=='write':
            return 'write'
        return 'view'

    return {
        '查看者准入':查看者准入,
        '忘记中继访问':忘记中继访问,
        '作废中继访问':作废中继访问,
        '采纳中继访问':采纳中继访问,
        '读中继权威':读中继权威,
        '刷新中继访问':刷新中继访问,
        '可驱动档位':可驱动档位,
    }
