'一份分享注册时带上的握手网址。缺的可选字段就不发，让旧中继读成更窄的分享'
from __future__ import annotations
from urllib.parse import urlencode
from ...liveshare协议 import 协议版本,能力
from ..宿主.隧道与中继.中继地址 import 拆分中继端点
__all__=['注册网址']

def 注册网址(规格:dict)->str:
    '带上本构建读帧的版本和额外能力'
    #https 换成 wss，http 换成 ws
    端点=拆分中继端点(规格['relay'])
    源=端点['origin']
    if 源.startswith('https:'):
        源='wss:'+源[len('https:'):]
    else:
        源='ws:'+源[len('http:'):]

    #必带的分享字段
    参数=[
        ('shareId',规格['shareId']),
        ('sessionId',规格['sessionId']),
        ('sessionTitle',规格['sessionTitle']),
        ('accessMode',规格['accessMode']),
        ('ownerDisplayName',规格['ownerDisplayName']),
    ]

    #可选字段缺了就不发
    if 规格.get('dshVersion') not in (None,''):
        参数.append(('dshVersion',规格['dshVersion']))
    if 规格.get('ownerInstanceId') not in (None,''):
        参数.append(('ownerInstanceId',规格['ownerInstanceId']))
    参数.append(('protocolVersion',str(协议版本)))
    参数.append(('capabilities',','.join(能力)))
    if 规格.get('allowsFork') is True:
        参数.append(('allowsFork','1'))
    if 'sessionMode' in 规格 and 规格['sessionMode'] is not None:
        参数.append(('sessionMode',规格['sessionMode']))
    if 规格.get('ownerProviderId') not in (None,''):
        参数.append(('ownerProviderId',规格['ownerProviderId']))
    if 规格.get('ownerTenantId') not in (None,''):
        参数.append(('ownerTenantId',规格['ownerTenantId']))
    for 主体 in 规格['allowedSubjectIds']:
        参数.append(('allowedSubjectId',主体))
    if 规格.get('expiresAt') not in (None,''):
        参数.append(('expiresAt',规格['expiresAt']))
    return 源+端点['basePath']+'/__tunnel_gateway__?'+urlencode(参数)
