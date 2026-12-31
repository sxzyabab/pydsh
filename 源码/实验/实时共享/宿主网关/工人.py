'所有者网关工人。一条线程上为每份分享保持一条到中继的套接字'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from ....基础设施.通用工具 import 当前毫秒
lazy from ....工具.线程调度 import 线程调度器
lazy from ...liveshare协议 import 隧道协议工具,查看者请求字段,分享访问状态
lazy from .中继拒绝 import 中继拒绝
lazy from .待定远程调用 import 待定远程调用
lazy from urllib.parse import urlencode,urlsplit,urlunsplit
lazy from ...liveshare协议 import 协议版本,能力
lazy from ..宿主.隧道与中继.中继地址 import 中继地址工具
lazy from .重试退避 import 下一重试退避,初始重试退避,重试稳定毫秒,重试已稳住
lazy from .网关套接字 import 网关套接字,打开
__all__=['跑网关工人','心跳间隔毫秒','最多错过心跳']

心跳间隔毫秒=25000
最多错过心跳=2

待定=待定远程调用()

def 跑网关工人(发送事件:可调用,取命令:可调用):
    '从队列取宿主命令，每份分享一条套接字。取命令返回 None 就退出'
    分享表={}
    发送事件({'type':'ready'})

    def 通知取消(请求:dict):
        发送事件({
            'type':'share-rpc-cancel',
            'registrationToken':请求['owner']['registrationToken'],
            'token':请求['token'],
            'shareId':请求['shareId'],
            'id':请求['id'],
        })

    def 清待定(连接:dict):
        for 请求 in 待定.清空(连接):
            通知取消(请求)

    def 去掉(标识:str):
        状态=分享表.get(标识)
        if 状态 is None:
            return
        状态['stopped']=True
        定时=状态.get('retryTimer')
        if 定时 is not None:
            定时()
        心跳=状态.get('heartbeat')
        if 心跳 is not None:
            心跳()
        分享表.pop(标识,None)

    def 处理帧(状态:dict,连接:dict,中继帧:object):
        #访问帧比手里的新才改规格并上交
        标识=状态['spec']['shareId']
        if type(中继帧) is 分享访问状态:
            if 状态['accessVersion'] is not None and 状态['accessVersion']>=中继帧.版本:
                return
            规格=dict(状态['spec'])
            规格.pop('expiresAt',None)
            规格['accessMode']=中继帧.访问模式
            规格['allowedSubjectIds']=list(中继帧.允许主体)
            规格['sessionMode']=中继帧.会话模式
            规格['allowsFork']=中继帧.允许分叉 is True
            if 中继帧.到期 is not None:
                规格['expiresAt']=中继帧.到期
            状态['spec']=规格
            状态['accessVersion']=中继帧.版本
            中继帧.注册令牌=状态['registrationToken']
            中继帧.分享标识=标识
            发送事件(中继帧.转字典())
            return

        #新的远程调用换掉同号的旧请求
        if 中继帧['type']=='share-rpc':
            先前=待定.取消(连接,中继帧['id'])
            if 先前 is not None:
                通知取消(先前)
            请求=待定.添加(标识,中继帧['id'],连接)
            发送事件({
                'type':'share-rpc-request',
                'registrationToken':连接['registrationToken'],
                'token':请求['token'],
                'id':中继帧['id'],
                'shareId':标识,
                'body':中继帧['body'],
                'actor':中继帧['actor'],
            })
            return
        if 中继帧['type']=='share-rpc-cancel':
            return

    def 连接(状态:dict):
        规格=状态['spec']
        规范=中继地址工具.规范化中继地址(规格['relay'])
        分段=urlsplit(规范)
        端点={'origin':urlunsplit((分段.scheme,分段.netloc,'','','')),'basePath':分段.path.rstrip('/')}
        源=端点['origin']
        if 源.startswith('https:'):
            源='wss:'+源[len('https:'):]
        else:
            源='ws:'+源[len('http:'):]
        参数=[
            ('shareId',规格['shareId']),
            ('sessionId',规格['sessionId']),
            ('sessionTitle',规格['sessionTitle']),
            ('accessMode',规格['accessMode']),
            ('ownerDisplayName',规格['ownerDisplayName']),
        ]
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
        网址=源+端点['basePath']+'/__tunnel_gateway__?'+urlencode(参数)
        请求头={'authorization':'Bearer '+状态['spec']['gatewayToken']}
        凭据=状态['spec'].get('ownerCredential')
        if isinstance(凭据,str) and 凭据!='':
            请求头['x-liveshare-owner-credential']=凭据
        套接字=网关套接字(网址,请求头)
        连接体={'socket':套接字,'registrationToken':状态['registrationToken']}
        状态['gateway']=连接体
        连接盒={'等心跳':False,'错过':0,'关闭原因':'unknown','握手状态':套接字.握手状态}

        def 心跳():
            if 状态['stopped'] or 状态.get('gateway') is not 连接体:
                return
            if 套接字.readyState!=打开:
                return
            if 连接盒['等心跳']:
                连接盒['错过']=连接盒['错过']+1
                if 连接盒['错过']>=最多错过心跳:
                    连接盒['关闭原因']='heartbeat-timeout missedPongs='+str(连接盒['错过'])
                    return
            else:
                连接盒['等心跳']=True
                套接字.ping()
            状态['heartbeat']=线程调度器.排期(心跳间隔毫秒,心跳)

        def 打开了():
            if 状态['stopped'] or 状态.get('gateway') is not 连接体:
                return
            状态['openedAt']=当前毫秒()
            发送事件({'type':'share-connected','registrationToken':状态['registrationToken'],'shareId':状态['spec']['shareId']})

        def 消息(数据:object):
            连接盒['等心跳']=False
            连接盒['错过']=0
            文本=隧道协议工具.原始文本(数据)
            中继帧=隧道协议工具.解析中继帧(文本)
            if 中继帧 is not None:
                if not 状态['stopped'] and 状态.get('gateway') is 连接体:
                    处理帧(状态,连接体,中继帧)
                return
            拒绝=隧道协议工具.不支持帧拒绝(文本)
            if 拒绝 is not None and not 状态['stopped'] and 状态.get('gateway') is 连接体:
                隧道协议工具.发送帧(套接字,拒绝)

        def 关闭(关闭码:int=1006,原因:bytes=b''):
            清待定(连接体)
            if 状态.get('gateway') is not 连接体:
                return
            心跳器=状态.get('heartbeat')
            if 心跳器 is not None:
                心跳器()
            状态['gateway']=None
            状态['accessVersion']=None
            if 状态['stopped']:
                return
            拒绝=中继拒绝(连接盒['握手状态'])
            if 拒绝 is not None:
                状态['stopped']=True
                分享表.pop(状态['spec']['shareId'],None)
                return
            if 状态.get('openedAt') is not None and 当前毫秒()-状态['openedAt']>=重试稳定毫秒:
                状态['retry']=重试已稳住()
            状态['openedAt']=None
            延迟=状态['retry']['delayMs']
            状态['retry']=下一重试退避(状态['retry'])
            def 再连():
                '退避到点后再连这一份分享'
                连接(状态)
            延迟毫秒=延迟 if 延迟>0 else 1#排期不接受非正延迟
            状态['retryTimer']=线程调度器.排期(延迟毫秒,再连)
            发送事件({'type':'share-closed','registrationToken':状态['registrationToken'],'shareId':状态['spec']['shareId']})

        def 出错(错误:object):
            if 状态['stopped'] or 状态.get('gateway') is not 连接体:
                return
            拒绝=中继拒绝(连接盒['握手状态'])
            细节=拒绝 if 拒绝 is not None else str(错误)
            连接盒['关闭原因']='gateway-error '+细节
            发送事件({
                'type':'share-error',
                'registrationToken':状态['registrationToken'],
                'shareId':状态['spec']['shareId'],
                'message':细节,
            })

        套接字.on('open',打开了)
        套接字.on('message',消息)
        套接字.on('close',关闭)
        套接字.on('error',出错)
        套接字.on('unexpected-response',lambda 状态码:出错(RuntimeError('status '+str(状态码))))
        套接字.开始()
        if 套接字.readyState==打开:
            打开了()
            心跳()
        elif 套接字.握手状态 is not None:
            出错(RuntimeError('handshake '+str(套接字.握手状态)))

    def 增加(规格:dict,令牌:str):
        现存分享=分享表.get(规格['shareId'])
        if 现存分享 is not None and 现存分享['registrationToken']==令牌:
            return
        去掉(规格['shareId'])
        状态={
            'spec':规格,'registrationToken':令牌,'accessVersion':None,'gateway':None,
            'heartbeat':None,'retryTimer':None,'retry':dict(初始重试退避),'openedAt':None,'stopped':False,
        }
        分享表[规格['shareId']]=状态
        连接(状态)

    #取命令直到 None。应答、增删和停机
    while True:
        命令=取命令()
        if 命令 is None:
            break
        解析=隧道协议工具.解析工人命令(命令) if 命令.get('type')!='share-rpc-response' else 命令
        if not isinstance(命令,dict):
            continue
        if 命令.get('type')=='share-rpc-response':
            主人=None if 命令.get('shareId') not in 分享表 else 分享表[命令['shareId']].get('gateway')
            if 主人 is None or 主人['registrationToken']!=命令.get('registrationToken'):
                continue
            请求=待定.取走(命令)
            if 请求 is None:
                continue
            套接字=请求['owner']['socket']
            if 套接字.readyState==打开:
                应答帧={'type':'share-rpc-res','id':命令['id'],'status':命令['status']}
                if 'body' in 命令:
                    应答帧['body']=命令['body']
                隧道协议工具.发送帧(套接字,应答帧)
            continue
        if 命令.get('type')=='add-share':
            增加(命令['share'],命令['registrationToken'])
        elif 命令.get('type')=='remove-share':
            去掉(命令['shareId'])
        elif 命令.get('type')=='shutdown':
            for 标识 in list(分享表):
                去掉(标识)
            return
    for 标识 in list(分享表):
        去掉(标识)
