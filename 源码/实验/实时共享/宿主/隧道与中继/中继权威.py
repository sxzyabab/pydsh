'中继对一份分享的访问陈述，以及采纳它的读取'
from __future__ import annotations
lazy import json
lazy import urllib.request
lazy from urllib.parse import urlencode,urlsplit,urlunsplit
lazy from .....基础设施.通用工具 import 当前毫秒
lazy from ....liveshare协议 import 身份工具,隧道协议工具,分享访问状态
lazy from ..分叉.分叉策略 import 判断已过期
lazy from ..线路json import 线路json工具
__all__=['请求者仍准入','授予主体的身份','创建中继权威','分享访问摘要','访问选择']

class 访问选择:
    '一条访问控制选择'
    def __init__(自身,提供方:str,租户:str,主体:str,身份键:str):
        '四样都要齐'
        自身.提供方=提供方
        自身.租户=租户
        自身.主体=主体
        自身.身份键=身份键

    def 转字典(自身)->dict:
        '落盘与列表仍按线协议键'
        return {'providerId':自身.提供方,'tenantId':自身.租户,'subjectId':自身.主体,'identityKey':自身.身份键}

    @staticmethod
    def 从原始(候选:dict)->访问选择:
        '状态文件里的一条选择收成对象'
        return 访问选择(候选['providerId'],候选['tenantId'],候选['subjectId'],候选['identityKey'])

class 分享访问摘要:
    '一份分享的访问模式与名单'
    def __init__(自身,模式:str,选中:tuple,部署主体:tuple,分享主体:tuple,被部署主体放宽:bool,身份键名单:bool):
        '选中是访问选择对象的元组'
        自身.模式=模式
        自身.选中=选中
        自身.部署主体=部署主体
        自身.分享主体=分享主体
        自身.被部署主体放宽=被部署主体放宽
        自身.身份键名单=身份键名单

    def 转字典(自身)->dict:
        '落盘与列表仍按线协议键'
        return {
            'mode':自身.模式,
            'selected':[项.转字典() for 项 in 自身.选中],
            'deploymentAllowedSubjectIds':list(自身.部署主体),
            'shareAllowedSubjectIds':list(自身.分享主体),
            'broadenedByDeploymentSubjects':自身.被部署主体放宽,
            'identityKeyAcl':自身.身份键名单,
        }

    def 复制(自身)->分享访问摘要:
        '改名单前先拷一份'
        return 分享访问摘要(自身.模式,tuple(自身.选中),tuple(自身.部署主体),tuple(自身.分享主体),自身.被部署主体放宽,自身.身份键名单)

    @staticmethod
    def 从原始(候选:dict)->分享访问摘要:
        '状态文件里的访问摘要收成对象。approval 读成 selected'
        模式='selected' if 候选['mode']=='approval' else 候选['mode']
        return 分享访问摘要(
            模式,
            tuple(访问选择.从原始(项) for 项 in 候选['selected']),
            tuple(候选['deploymentAllowedSubjectIds']),
            tuple(候选['shareAllowedSubjectIds']),
            候选['broadenedByDeploymentSubjects'],
            候选['identityKeyAcl'],
        )

def 请求者仍准入(分享:object,请求者:dict)->bool:
    '空名单的 open 分享放行整个组织。否则主体标识或身份键在名单里'
    名单=分享.允许主体
    if len(名单)==0:
        return 分享.访问模式=='open'
    return 请求者['subjectId'] in 名单 or 身份工具.身份键(请求者) in 名单

def 同样字符串集(左侧:object,右侧:object)->bool:
    '两边成员一样，不管顺序'
    if len(左侧)!=len(右侧):
        return False
    左侧集=set(左侧)
    return all(成员 in 左侧集 for 成员 in 右侧)

def 授予主体的身份(主体标识:str,所有者身份:object)->dict|None:
    '能从键解析就用键。否则用本机身份的提供方和租户配上这个主体'
    解析=身份工具.键到身份(主体标识)
    if 解析 is not None:
        return 解析
    if 所有者身份 is None:
        return None
    return {'providerId':所有者身份.提供方,'tenantId':所有者身份.租户,'subjectId':主体标识}

def 访问摘要(分享:object,名单:object,部署主体:object,所有者身份:object)->分享访问摘要:
    '按中继陈述的主体重写这份分享的访问摘要'
    选中主体={}
    原选=() if 分享.访问 is None else 分享.访问.选中
    for 原主体 in 原选:
        if 原主体.身份键 in 名单:
            选中主体[原主体.身份键]=原主体
    for 主体键 in 名单:
        身份=身份工具.键到身份(主体键)
        if 身份 is not None:
            选中主体[主体键]=访问选择(身份['providerId'],身份['tenantId'],身份['subjectId'],主体键)
            continue
        if 主体键 in 部署主体:
            continue
        回落=授予主体的身份(主体键,所有者身份)
        if 回落 is not None:
            回落键=身份工具.身份键(回落)
            选中主体[回落键]=访问选择(回落['providerId'],回落['tenantId'],回落['subjectId'],回落键)
    return 分享访问摘要(
        分享.访问模式,tuple(选中主体.values()),tuple(部署主体),tuple(名单),
        any(主体 in 名单 for 主体 in 部署主体),True,
    )

def 中继请求(默认中继:str,分享:object)->dict:
    '读 __liveshare/requests。连不上就 502'
    分段=urlsplit(默认中继+'/__liveshare/requests')
    网址=urlunsplit((分段.scheme,分段.netloc,分段.path,urlencode([('shareId',分享.分享标识)]),''))
    try:
        要求=urllib.request.Request(网址,headers={'authorization':'Bearer '+分享.网关令牌})
        with urllib.request.urlopen(要求,timeout=5) as 应答:
            文本=应答.read().decode('utf-8')
            return {'ok':200<=应答.status<300,'status':应答.status,'text':文本}
    except Exception:
        return {'ok':False,'status':502,'text':json.dumps({'error':'relay-unavailable'})}

def 读权威快照(默认中继:str,分享:object)->dict:
    '应答里的 share-access-state。读不到就不可用'
    try:
        应答=中继请求(默认中继,分享)
        if not 应答['ok']:
            return {'ok':False}
        数据=json.loads(应答['text'])
        if not 线路json工具.是记录(数据):
            return {'ok':False}
        帧=dict(数据)
        帧['type']='share-access-state'
        状态=隧道协议工具.解析分享访问状态(帧)
        结果={'ok':True}
        if 状态 is not None:
            结果['accessState']=状态
        return 结果
    except Exception:
        return {'ok':False}

def 创建中继权威(依赖:dict)->dict:
    '持有每个分享最后一帧，并用世代挡住过期的读取'
    权威={}
    世代={}

    def 世代号(分享标识:str)->int:
        return 世代.get(分享标识,0)

    def 查看者准入(分享标识:str,查看者:dict)->bool:
        状态=权威.get(分享标识)
        return (not 依赖['disposed']()) and 状态 is not None and not 判断已过期(状态.到期,当前毫秒()) and 请求者仍准入(状态,查看者)

    def 忘记中继访问(分享标识:str):
        权威.pop(分享标识,None)
        依赖['accessChanged']()

    def 作废中继访问(分享标识:str):
        世代[分享标识]=世代号(分享标识)+1
        权威.pop(分享标识,None)
        依赖['viewerRead']().关闭分享(分享标识)
        依赖['accessChanged']()

    def 采纳中继访问(分享标识:str,状态:object):
        '只采纳更新的帧。中继没说分叉开关时留下所有者自己的决定'
        #已拆掉，或这帧不比手里的新，就丢掉
        if 依赖['disposed']():
            return
        先前=权威.get(分享标识)
        if type(状态) is not 分享访问状态:
            状态=分享访问状态.从原始(状态)
            if 状态 is None:
                return
        if 先前 is not None and 先前.版本>=状态.版本:
            return
        权威[分享标识]=状态
        分享=依赖['ownerShares'].get(分享标识)
        if 分享 is None:
            return

        #按这帧改访问。分叉开关没说就留着
        下一分叉=分享.允许分叉 if 状态.允许分叉 is None else 状态.允许分叉
        下一=分享.复制()
        下一.到期=None
        下一.访问模式=状态.访问模式
        下一.允许主体=list(状态.允许主体)
        下一.允许分叉=下一分叉
        改过=分享.复制()
        改过.访问模式=状态.访问模式
        下一.访问=访问摘要(改过,状态.允许主体,依赖['allowedSubjectIds'],依赖['ownerIdentity'])
        下一.修订=分享.修订+1
        if 状态.到期 is not None:
            下一.到期=状态.到期

        #档位、名单或到期变了就复检，并关掉孩子的流
        依赖['ownerShares'][分享标识]=下一
        依赖['scheduleShareExpiry'](下一)
        if 先前 is not None and (
            先前.会话模式!=状态.会话模式
            or 先前.允许分叉!=下一分叉
            or 先前.访问模式!=状态.访问模式
            or not 同样字符串集(先前.允许主体,状态.允许主体)
            or 先前.到期!=状态.到期
        ):
            依赖['viewerRead']().复检准入(分享标识)
            for 孩子 in 依赖['forks'].列出分享(分享标识):
                if not 查看者准入(分享标识,孩子.creator) or 状态.允许分叉 is not True:
                    依赖['viewerRead']().关闭查看者流(分享标识,孩子.creator)
            依赖['reconcileSourceAccess'](分享.会话标识)
        依赖['accessChanged']()

    def 读中继权威(分享:object)->dict:
        '读完再对世代和令牌。对不上或没有快照就作废'
        当时世代=世代号(分享.分享标识)
        快照=读权威快照(分享.中继,分享)
        当前=依赖['ownerShares'].get(分享.分享标识)
        if 依赖['disposed']() or 当时世代!=世代号(分享.分享标识) or 当前 is None or 当前.网关令牌!=分享.网关令牌 or 当前.中继!=分享.中继:
            return {'ok':False}
        if not 快照['ok'] or 'accessState' not in 快照:
            作废中继访问(分享.分享标识)
            return {'ok':False}
        采纳中继访问(分享.分享标识,快照['accessState'])
        return 快照

    def 刷新中继访问(分享标识:str):
        '入口处刷新。读不到就抛'
        分享=依赖['ownerShares'].get(分享标识)
        if 依赖['disposed']() or 分享 is None:
            raise RuntimeError('share-not-found')
        if not 读中继权威(分享)['ok']:
            raise RuntimeError('中继访问状态不可用')

    def 可驱动档位(分享标识:str)->str|None:
        '取本机记录和中继报告里更窄的那个。过期或还没报告就不能驱动'
        分享=依赖['ownerShares'].get(分享标识)
        if 依赖['disposed']() or 分享 is None or 判断已过期(分享.到期,当前毫秒()):
            return None
        报告=None if 分享标识 not in 权威 else 权威[分享标识].会话模式
        if 报告 is None:
            return None
        if 报告=='write' and 分享.会话模式=='write':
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
