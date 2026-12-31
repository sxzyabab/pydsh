'监督隧道工人：注册、到期、欠中继的删除，以及每份凭据该出示给哪个地址'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy import secrets
lazy import threading
lazy from .....工具.线程调度 import 线程调度器
lazy from .....基础设施.通用工具 import 当前毫秒
lazy import datetime
lazy import urllib.request
lazy from urllib.parse import quote,urlencode,urlsplit,urlunsplit
lazy from ...所有者身份 import 获取身份主体标签
lazy from ...查看者通道 import 解析查看者请求
lazy from ...宿主网关.中继拒绝 import 中继拒绝状态
lazy from ..线路json import 线路json工具
lazy from .中继地址 import 中继地址工具
lazy from .....工具.时间 import 时间文本工具
lazy from ..所有者.所有者凭据文件 import 所有者凭据,所有者凭据工具
lazy from .隧道工人 import 隧道工人,工人命令
__all__=['创建隧道监督','刷新后的标题','工人命令','最长到期定时毫秒']

最长到期定时毫秒=2**31-1
待删除重试毫秒=30000
待删除最长等待毫秒=30*60*1000
组件安全="-_.!~*'()"

def 解析时刻(文本:object)->float|None:
    '解析不了就没有'
    if not isinstance(文本,str):
        return None
    试文本=文本[:-1]+'+00:00' if 文本.endswith('Z') else 文本
    try:
        时刻=datetime.datetime.fromisoformat(试文本)
    except ValueError:
        return None
    if 时刻.tzinfo is None:
        时刻=时刻.replace(tzinfo=datetime.timezone.utc)
    return 时刻.timestamp()*1000

def 读取非空文本(候选:object)->str|None:
    '空串当没有'
    if not isinstance(候选,str) or 候选=='':
        return None
    return 候选

def 刷新后的标题(已记录:str,当前:object)->str|None:
    '会话标题变了才换。空的不换'
    if isinstance(当前,str) and 当前!='' and 当前!=已记录:
        return 当前
    return None

def 传输失败(错误:object)->str:
    '对话框原样印这段'
    错误码=getattr(错误,'errno',None)
    消息=str(错误)
    if isinstance(错误码,str):
        return 错误码+': '+消息
    return 消息

def 创建隧道监督(依赖:dict)->dict:
    '工人、到期和凭据事实都挂在这一份上'
    等待={}
    到期表={}
    工人=None
    待删除定时=None
    待删除等待=待删除重试毫秒
    事实表={}

    def 确保工人()->object:
        nonlocal 工人
        if 工人 is not None:
            return 工人
        工人=隧道工人(依赖['ctx'],{'command':工人命令()})
        工人.开始()
        return 工人

    def 发送(命令:dict):
        if 命令.get('type')=='remove-share':
            依赖['relay']['作废中继访问'](命令['shareId'])
        确保工人().发送(命令)

    def 结算(事件:dict):
        #访问帧交给中继权威
        if 事件.get('type')=='share-access-state':
            依赖['relay']['采纳中继访问'](事件['shareId'],事件)
            return

        #读者请求丢到线程里回答
        if 事件.get('type')=='share-rpc-request':
            请求=解析查看者请求(事件.get('body'))
            if 请求 is None:
                发送({
                    'type':'share-rpc-response','token':事件['token'],'id':事件['id'],
                    'shareId':事件['shareId'],'status':400,'body':{'error':'invalid viewer request'},
                })
                return
            def 执行回答():
                try:
                    结果=依赖['viewerRead']().回答(事件['shareId'],请求,事件['actor'],None)
                    发送({
                        'type':'share-rpc-response','token':事件['token'],'id':事件['id'],
                        'shareId':事件['shareId'],'status':结果['status'],'body':结果.get('body'),
                    })
                except Exception:
                    发送({
                        'type':'share-rpc-response','token':事件['token'],'id':事件['id'],
                        'shareId':事件['shareId'],'status':500,'body':{'error':'viewer-read-failed'},
                    })
            threading.Thread(target=执行回答,daemon=True).start()
            return

        #连上或断开改在线，并唤醒等注册的人
        if 事件.get('type')=='share-connected':
            依赖['relay']['忘记中继访问'](事件['shareId'])
            分享=依赖['ownerShares'].get(事件['shareId'])
            if 分享 is not None:
                分享.在线=True
            冲掉待删除(等待=False)
        elif 事件.get('type') in ('share-error','share-closed'):
            依赖['relay']['作废中继访问'](事件['shareId'])
            分享=依赖['ownerShares'].get(事件['shareId'])
            if 分享 is not None:
                分享.在线=False
        if 事件.get('type') not in ('share-connected','share-error'):
            return
        等待项=等待.pop(事件['shareId'],None)
        if 等待项 is None:
            return
        等待项['timer']()
        if 事件['type']=='share-connected':
            等待项['结果']={'ok':True}
        else:
            结果={'ok':False}
            if 事件.get('message'):
                结果['error']=事件['message']
            等待项['结果']=结果
        等待项['完成'].set()

    依赖['ctx'].监听('liveshare/gateway-event',结算)#工人事件走 context 广播

    def 等待分享(分享标识:str,超时毫秒:int|float)->可调用:
        '到点还没连上就是 gateway-timeout'
        盒={'结果':None,'完成':threading.Event(),'timer':None}
        def 到时():
            等待.pop(分享标识,None)
            盒['结果']={'ok':False,'error':'gateway-timeout'}
            盒['完成'].set()
        定时=线程调度器.排期(超时毫秒,到时)
        盒['timer']=定时
        等待[分享标识]=盒
        def 等待结果()->object:
            盒['完成'].wait()
            return 盒['结果']
        return 等待结果

    def 安排到期一步(分享标识:str,会话标识:str,延迟:int|float):
        def 到时():
            到期表.pop(分享标识,None)
            分享=依赖['ownerShares'].get(分享标识)
            时刻=None if 分享 is None else 解析时刻(分享.到期)
            现在=当前毫秒()
            if 时刻 is not None and 时刻>现在:
                安排到期一步(分享标识,会话标识,时刻-现在)
                return
            依赖['viewerRead']().关闭分享(分享标识)
            依赖['reconcileSourceAccess'](会话标识)
            依赖['accessChanged']()
        #排期不接受非正延迟，已到期改为尽快
        延迟毫秒=max(0,min(延迟,最长到期定时毫秒))
        if 延迟毫秒<=0:
            延迟毫秒=1
        定时=线程调度器.排期(延迟毫秒,到时)
        到期表[分享标识]=定时

    def 安排分享到期(分享:object):
        旧定时=到期表.pop(分享.分享标识,None)
        if 旧定时 is not None:
            旧定时()
        时刻=解析时刻(分享.到期)
        if 时刻 is None:
            return
        安排到期一步(分享.分享标识,分享.会话标识,时刻-当前毫秒())

    def 清除分享到期(分享标识:str):
        旧定时=到期表.pop(分享标识,None)
        if 旧定时 is not None:
            旧定时()

    def 删除中继行(中继:str,分享标识:str,令牌:str)->bool:
        分段=urlsplit(中继+'/__liveshare/share')
        网址=urlunsplit((分段.scheme,分段.netloc,分段.path,urlencode([('shareId',分享标识)]),''))
        try:
            要求=urllib.request.Request(网址,method='DELETE',headers={'authorization':'Bearer '+令牌})
            with urllib.request.urlopen(要求,timeout=5) as 应答:
                return 200<=应答.status<300 or 应答.status==404
        except Exception as 错误:
            状态=getattr(错误,'code',None)
            if 状态==404:
                return True
            return False

    def 冲掉待删除(等待:bool=True):
        if len(依赖['pendingRemovals'])==0:
            安排待删除重试()
            return
        def 冲掉一轮():
            nonlocal 待删除等待
            送到=False
            for 待删项 in list(依赖['pendingRemovals'].values()):
                if 删除中继行(待删项.中继,待删项.分享标识,待删项.网关令牌):
                    依赖['pendingRemovals'].pop(待删项.分享标识,None)
                    送到=True
            if 送到:
                待删除等待=待删除重试毫秒
                try:
                    依赖['persistOwnerState']()
                except Exception:#持久化失败不撤回删除
                    pass
            安排待删除重试()
        if 等待:
            冲掉一轮()
        else:
            threading.Thread(target=冲掉一轮,daemon=True).start()

    def 安排待删除重试():
        nonlocal 待删除定时,待删除等待
        if 待删除定时 is not None:
            待删除定时()
            待删除定时=None
        if len(依赖['pendingRemovals'])==0 or 依赖['disposed']():
            return
        等待毫秒=待删除等待
        待删除等待=min(待删除等待*2,待删除最长等待毫秒)
        def 到时():
            nonlocal 待删除定时
            待删除定时=None
            冲掉待删除(等待=False)
        待删除定时=线程调度器.排期(等待毫秒,到时)

    def 调和分享标题():
        会话表=依赖['ctx'].get('sessions')
        标题表=依赖['ctx'].get('sessionTitle')
        if 会话表 is None or 标题表 is None:
            if 会话表 is None:
                依赖['ctx'].日志.警告('缺 sessions，分享标题刷新未注册')
            if 标题表 is None:
                依赖['ctx'].日志.警告('缺 sessionTitle，分享标题刷新未注册')
            return
        for 分享 in list(依赖['ownerShares'].values()):
            会话=会话表.get(分享.会话标识) if hasattr(会话表,'get') else None
            if 会话 is None:
                continue
            快照=标题表.获取标题(会话)
            标题=刷新后的标题(分享.会话标题,None if 快照 is None else 快照.get('title'))
            if 标题 is None:
                continue
            下一=分享.复制()
            下一.会话标题=标题
            下一.修订=分享.修订+1
            依赖['ownerShares'][下一.分享标识]=下一
            发送({'type':'remove-share','shareId':下一.分享标识})
            发送({'type':'add-share','share':分享规格(下一,依赖['storedCredential']())})
            依赖['persistOwnerState']()

    def 面向读者的名字(中继:str,凭据:object)->str:
        状态=所有者身份状态(中继,{},凭据)
        显示=读取非空文本(状态.get('displayName'))
        if 显示 is not None:
            return 显示
        主体=读取非空文本(状态.get('subjectId'))
        if 主体 is None:
            return urlsplit(中继).netloc
        return 获取身份主体标签(主体)

    def 可注册凭据(中继:str,凭据:object)->str|None:
        if 凭据 is None:
            return None
        if 凭据.中继!=中继地址工具.规范化中继地址(中继):
            return None
        return 凭据.凭据

    def 分享规格(分享:object,凭据:object)->dict:
        出示=可注册凭据(分享.中继,凭据)
        规格={
            'shareId':分享.分享标识,'sessionId':分享.会话标识,'sessionTitle':分享.会话标题,
            'accessMode':分享.访问模式,'relay':分享.中继,'gatewayToken':分享.网关令牌,
            'ownerDisplayName':面向读者的名字(分享.中继,凭据),
            'ownerInstanceId':依赖['instanceId'],
            'allowedSubjectIds':list(dict.fromkeys(list(依赖['allowedSubjectIds'])+list(分享.允许主体))),
            'allowsFork':分享.允许分叉,'sessionMode':分享.会话模式,
        }
        规格.update(依赖.get('ownerContext') or {})
        if 出示 is not None:
            规格['ownerCredential']=出示
        if 分享.到期 is not None:
            规格['expiresAt']=分享.到期
        return 规格

    def 重新注册离线(中继:str,凭据:object):
        for 分享 in list(依赖['ownerShares'].values()):
            if 依赖['disposed']() or 分享.中继!=中继 or 分享.在线:
                continue
            发送({'type':'add-share','share':分享规格(分享,凭据)})

    def 事实(中继:str)->dict:
        规范=中继地址工具.规范化中继地址(中继)
        现存事实=事实表.get(规范)
        if 现存事实 is None:
            现存事实={}
            事实表[规范]=现存事实
        return 现存事实

    def 凭据用于中继(中继:str,凭据:object)->str|None:
        规范=中继地址工具.规范化中继地址(中继)
        if 所有者凭据工具.所有者凭据状态(凭据,规范,当前毫秒())=='verified':
            return None if 凭据 is None else 凭据.凭据
        return None

    def 可认领凭据(中继:str)->str|None:
        规范=中继地址工具.规范化中继地址(中继)
        凭据=依赖['storedCredential']()
        if 凭据 is None or 凭据.中继!=规范:
            return None
        return 凭据.凭据

    def 采纳期限(中继:str,出示:str,报告:object):
        到期=None
        if isinstance(报告,str) and 报告!='':
            毫秒=所有者凭据工具.解析时刻(报告)
            if 毫秒 is not None:
                到期=时间文本工具.毫秒转Z结尾文本(毫秒)
        当前=依赖['storedCredential']()
        if 到期 is None or 当前 is None or 当前.中继!=中继地址工具.规范化中继地址(中继) or 当前.凭据!=出示:
            return
        if 当前.到期==到期:
            return
        提交=当前.换到期(到期)
        try:
            所有者凭据工具.保存所有者凭据(依赖['ownerCredentialFile'],提交)
        except Exception:
            return
        依赖['setStoredCredential'](提交)

    def 探测凭据支持(中继:str):
        规范=中继地址工具.规范化中继地址(中继)
        这份=事实(规范)
        出示=可认领凭据(规范)
        try:
            请求头={}
            if 出示 is not None:
                请求头['x-liveshare-owner-credential']=出示
            要求=urllib.request.Request(规范+'/__liveshare/owner-credential',headers=请求头)
            with urllib.request.urlopen(要求,timeout=5) as 应答:
                if 依赖['disposed']():
                    return
                正文=json.loads(应答.read().decode('utf-8') or '{}')
            if 依赖['disposed']():
                return
            这份['supportsCredentials']=isinstance(正文,dict) and 正文.get('supported') is True
            if 出示 is not None and isinstance(正文,dict):
                采纳期限(规范,出示,正文.get('ownerCredentialExpiresAt'))
        except Exception:
            return

    def 认领已有分享(中继:str,凭据文本:str|None)->dict:
        认领=0
        跳过=0
        if 凭据文本 is None or 依赖['disposed']():
            return {'claimed':认领,'skipped':跳过}
        for 分享 in list(依赖['ownerShares'].values()):
            if 依赖['disposed']():
                break
            if 中继地址工具.规范化中继地址(分享.中继)!=中继:
                continue
            try:
                查询=quote(分享.分享标识,safe=组件安全)
                要求=urllib.request.Request(
                    分享.中继+'/__liveshare/share/claim?shareId='+查询,
                    data=b'',
                    method='POST',
                    headers={'authorization':'Bearer '+分享.网关令牌,'x-liveshare-owner-credential':凭据文本},
                )
                with urllib.request.urlopen(要求,timeout=30) as 应答:
                    正文=json.loads(应答.read().decode('utf-8') or '{}')
                if isinstance(正文,dict):
                    采纳期限(中继,凭据文本,正文.get('ownerCredentialExpiresAt'))
                    if 正文.get('claimed') is True:
                        认领=认领+1
                    else:
                        跳过=跳过+1
            except Exception:
                continue
        return {'claimed':认领,'skipped':跳过}

    def 所有者身份状态(中继:str,额外:dict,凭据:object)->dict:
        规范=中继地址工具.规范化中继地址(中继)
        这份=事实(规范)
        if 这份.get('supportsCredentials') is False:
            状态='relay-unsupported'
        else:
            状态=所有者凭据工具.所有者凭据状态(凭据,规范,当前毫秒())
        绑定=凭据 if 凭据 is not None and 凭据.中继==规范 else None
        认领=额外.get('claim') if isinstance(额外,dict) and 'claim' in 额外 else 这份.get('claim')
        结果={'state':状态,'relay':规范}
        if 绑定 is not None:
            if 绑定.显示名 is not None:
                结果['displayName']=绑定.显示名
            if 绑定.主体 is not None:
                结果['subjectId']=绑定.主体
            if 绑定.头像 is not None:
                结果['avatarUrl']=绑定.头像
            if 绑定.到期 is not None:
                结果['expiresAt']=绑定.到期
        if isinstance(额外,dict) and 'renewed' in 额外:
            结果['renewed']=额外['renewed']
        if 认领 is not None:
            结果['claim']=认领
        return 结果

    def 探测连通(中继:str)->dict:
        try:
            要求=urllib.request.Request(中继,method='GET')
            with urllib.request.urlopen(要求,timeout=5) as 应答:
                应答.read(1)
            return {'ok':True,'httpReachable':True,'blocking':False}
        except Exception as 错误:
            return {'ok':False,'httpReachable':False,'blocking':True,'error':中继+': '+传输失败(错误)}

    def 探测发布(中继:str,规格:dict)->dict:
        标识='test-'+线路json工具.编码base64网址(secrets.token_bytes(6))
        等待连通=等待分享(标识,12000)
        一份=dict(规格)
        一份['shareId']=标识
        发送({'type':'add-share','share':一份})
        落定=等待连通()
        发送({'type':'remove-share','shareId':标识})
        if 落定['ok']:
            return {'ok':True,'blocking':False}
        拒绝=None if 落定.get('error') is None else 中继拒绝状态(落定['error'])
        if 拒绝 is None:
            结果={'ok':False,'blocking':False}
            if 落定.get('error') is not None:
                结果['error']=中继+': '+落定['error']
            return 结果
        if 拒绝 in (401,403):
            说明=中继+'：这个地址不接受此宿主的所有者凭据（relay refused registration status='+str(拒绝)+'）'
        else:
            说明=中继+'：中继拒绝了这次登记（relay refused registration status='+str(拒绝)+'）'
        return {'ok':False,'blocking':True,'error':说明}

    def 拆除(关掉查看:可调用):
        if 待删除定时 is not None:
            待删除定时()
        关掉查看()
        for 定时 in list(到期表.values()):
            定时()
        到期表.clear()
        for 等待项 in list(等待.values()):
            等待项['timer']()
            等待项['结果']={'ok':False,'error':'host disposed'}
            等待项['完成'].set()
        等待.clear()
        if 工人 is not None:
            工人.停止()

    return {
        '发送':发送,'等待分享':等待分享,'分享规格':分享规格,'安排分享到期':安排分享到期,
        '清除分享到期':清除分享到期,'冲掉待删除':冲掉待删除,'安排待删除重试':安排待删除重试,
        '删除中继行':删除中继行,'调和分享标题':调和分享标题,'事实':事实,
        '探测凭据支持':探测凭据支持,'认领已有分享':认领已有分享,'凭据用于中继':凭据用于中继,
        '可认领凭据':可认领凭据,'重新注册离线':重新注册离线,'探测连通':探测连通,
        '探测发布':探测发布,'所有者身份状态':所有者身份状态,'拆除':拆除,
    }
