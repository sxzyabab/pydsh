'liveshareShares 背后的十二项所有者操作。失败用 liveshareShares/ 码并入文本'
from __future__ import annotations
lazy import json,secrets
lazy from urllib.parse import quote,urlencode,urlsplit,urlunsplit
lazy from .....基础设施.通用工具 import 是否整值数
lazy from .....基础设施.通用工具 import 当前毫秒
lazy from .....工具.时间 import 时间文本工具
lazy from .....工具.值 import json值工具
lazy from ..线路json import 线路json工具
lazy from ..隧道与中继.中继地址 import 中继地址工具
lazy from ..查看者.查看者能力选择 import 读查看者能力选择,能力不合法,插件不认识,端点未提供
lazy from .所有者分享视图 import 所有者分享视图
lazy from ..所有者.所有者持久化 import 持久分享,待删除分享
lazy from ..隧道与中继.中继权威 import 分享访问摘要
__all__=['所有者分享操作','最长分享分钟']

最长分享分钟=7*24*60
组件安全="-_.!~*'()"

class 所有者分享操作工具:
    '所有者分享操作里的失败、时刻、中继地址与声明能力'
    @staticmethod
    def 现在毫秒()->int|float:
        '当前纪元毫秒'
        return 当前毫秒()

    @staticmethod
    def 失败(码:str,消息:str):
        '抛一条带稳定码文本的所有者操作失败'
        raise RuntimeError(消息+' (liveshareShares/'+码+')')

    @staticmethod
    def 是中继地址(地址:object)->bool:
        '能规范化才算能用'
        try:
            中继地址工具.规范化中继地址(地址)
            return True
        except Exception:
            return False

    @staticmethod
    def 声明能力(声明:object)->object:
        '中文方法或上游英文方法'
        方法=getattr(声明,'列出已声明能力',None)
        if 方法 is None:
            方法=声明.declaredCapabilities
        return 方法()

class 所有者分享操作:
    '每一项操作自己排副作用的次序'
    def __init__(自身,依赖:dict):
        '记下这份宿主的分享表、中继权威和工人通道'
        自身.依赖=依赖

    def 创建(自身,请求:dict)->dict:
        '先要地址和凭据，注册落定之后才写入，写入成功才装执行层'
        #没有会话、地址或凭据就失败
        if 请求.get('sessionId','')=='':
            所有者分享操作工具.失败('missing-session-id','create 需要 sessionId')
        标题=请求['sessionId'] if not isinstance(请求.get('sessionTitle'),str) or 请求['sessionTitle']=='' else 请求['sessionTitle']
        访问模式=请求['accessMode'] if 'accessMode' in 请求 and 请求['accessMode'] is not None else 'open'
        地址=自身.依赖['effectiveRelay']()
        if 地址 is None:
            所有者分享操作工具.失败('relay-url-required','还没有保存 Liveshare 服务器地址；请先在分享对话框里保存一个')
        中继=中继地址工具.规范化中继地址(地址)
        凭据=自身.依赖['storedCredential']()
        隧道=自身.依赖['tunnel']
        if 隧道.凭据用于中继(中继,凭据) is None:
            身份=隧道.所有者身份状态(中继,{},凭据)
            if 身份['state']=='relay-unsupported':
                所有者分享操作工具.失败('relay-upgrade-required',中继+' 不绑定所有者身份')
            所有者分享操作工具.失败('owner-login-required','没有为 '+中继+' 保存已验证的所有者凭据')

        #期限、名单和草稿
        if 'ttlMinutes' in 请求:
            分钟=请求['ttlMinutes']
            if not 是否整值数(分钟) or 分钟<=0 or 分钟>最长分享分钟:
                所有者分享操作工具.失败('invalid-ttl','ttlMinutes 超出允许范围')
        else:
            分钟=None
        到期=None if 分钟 is None else 时间文本工具.毫秒转Z结尾文本(所有者分享操作工具.现在毫秒()+分钟*60000)
        请求主体=请求['allowedSubjectIds'] if isinstance(请求.get('allowedSubjectIds'),list) else []
        档位=请求['sessionMode'] if 'sessionMode' in 请求 and 请求['sessionMode'] is not None else 'view'
        允许分叉=请求.get('allowsFork') is True
        主体=list(dict.fromkeys(list(自身.依赖['allowedSubjectIds'])+list(请求主体)))
        分享标识=线路json工具.编码base64网址(secrets.token_bytes(9))
        令牌=线路json工具.编码base64网址(secrets.token_bytes(32))
        草稿=持久分享(
            分享标识,请求['sessionId'],标题,访问模式,
            '',中继,令牌,主体,1,'',允许分叉,档位,False,None,到期,None,
        )
        访问=分享访问摘要(
            访问模式,(),tuple(自身.依赖['allowedSubjectIds']),tuple(主体),
            len(自身.依赖['allowedSubjectIds'])>0,True,
        )

        #中继认下之后才写入。写失败就撤注册
        等待=隧道.等待分享(分享标识,15000)
        隧道.发送({'type':'add-share','share':隧道.分享规格(草稿,凭据)})
        结果=等待()
        if not 结果['ok']:
            隧道.发送({'type':'remove-share','shareId':分享标识})
            所有者分享操作工具.失败('relay-unavailable',结果.get('error') or 'relay-unavailable')
        创建于=时间文本工具.毫秒转Z结尾文本(所有者分享操作工具.现在毫秒())
        链接=中继+'/?shareId='+quote(分享标识,safe=组件安全)
        记录=持久分享(
            分享标识,请求['sessionId'],标题,访问模式,链接,中继,令牌,主体,1,创建于,
            允许分叉,档位,True,访问,到期,None,
        )
        自身.依赖['ownerShares'][分享标识]=记录
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            del 自身.依赖['ownerShares'][分享标识]
            隧道.清除分享到期(分享标识)
            隧道.发送({'type':'remove-share','shareId':分享标识})
            所有者分享操作工具.失败('owner-state-unavailable','所有者状态文件无法写入')

        #写入成功才安排到期并装执行层
        隧道.安排分享到期(自身.依赖['ownerShares'][分享标识])
        自身.依赖['applySourceAccess'](自身.依赖['ownerShares'][分享标识],None,'publish')
        return {'link':链接,'shareId':分享标识,'sessionId':请求['sessionId'],'sessionMode':档位,'access':访问.转字典()}

    def 列表(自身)->dict:
        '先对齐标题和欠下的删除，再按中继权威组装列表'
        隧道=自身.依赖['tunnel']
        隧道.调和分享标题()
        隧道.冲掉待删除(等待=False)
        视图=[]
        有变=False
        for 分享 in list(自身.依赖['ownerShares'].values()):
            自身.依赖['relay'].读中继权威(分享)
            下一=自身.依赖['ownerShares'].get(分享.分享标识)
            if 下一 is None:
                continue
            if 下一 is not 分享:
                有变=True
            视图.append(所有者分享视图(下一))
        if 有变:
            try:
                自身.依赖['persistOwnerState']()
            except Exception:
                所有者分享操作工具.失败('owner-state-unavailable','所有者状态文件无法写入')
        return {'shares':视图}

    def 停止(自身,请求:dict)->dict:
        '先拆本地，持久化成功之后才删中继上的行'
        分享=自身.依赖['ownerShares'].get(请求.get('shareId'))
        if 分享 is None:
            标识=请求.get('shareId')
            所有者分享操作工具.失败('share-not-found','share '+str(标识)+' is not published')
        标识=分享.分享标识
        隧道=自身.依赖['tunnel']
        隧道.发送({'type':'remove-share','shareId':标识})
        自身.依赖['viewerRead'].关闭分享(标识)
        自身.依赖['forks'].撤回分享(标识,时间文本工具.毫秒转Z结尾文本(所有者分享操作工具.现在毫秒()))
        del 自身.依赖['ownerShares'][标识]
        自身.依赖['reconcileSourceAccess'](分享.会话标识)
        自身.依赖['accessChanged']()
        隧道.清除分享到期(标识)
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            所有者分享操作工具.失败('owner-state-unavailable','所有者状态文件无法写入')
        已删=隧道.删除中继行(分享.中继,标识,分享.网关令牌)
        if not 已删:
            自身.依赖['pendingRemovals'][标识]=待删除分享(分享.中继,标识,分享.网关令牌)
            try:
                自身.依赖['persistOwnerState']()
            except Exception:
                所有者分享操作工具.失败('owner-state-unavailable','所有者状态文件无法写入')
            隧道.安排待删除重试()
            return {'ok':True,'relay':'unreachable'}
        return {'ok':True}

    def 更新权限(自身,请求:dict)->dict:
        '先落本地记录，再重新注册，最后重装执行层'
        #缺标识、缺变更、期限非法或分享不在
        if 请求.get('shareId','')=='':
            所有者分享操作工具.失败('missing-share-id','updatePermissions 需要 shareId')
        有期限='ttlMinutes' in 请求
        if 'sessionMode' not in 请求 and 'allowsFork' not in 请求 and not 有期限:
            所有者分享操作工具.失败('missing-permission','updatePermissions 需要权限或有效期的变更')
        if 有期限 and 请求['ttlMinutes'] is not None:
            分钟=请求['ttlMinutes']
            if not 是否整值数(分钟) or 分钟<=0 or 分钟>最长分享分钟:
                所有者分享操作工具.失败('invalid-ttl','ttlMinutes 超出允许范围')
        当前=自身.依赖['ownerShares'].get(请求['shareId'])
        if 当前 is None:
            所有者分享操作工具.失败('share-not-found','share '+请求['shareId']+' is not published')
        标识=请求['shareId']
        下一档=当前.会话模式 if 请求.get('sessionMode') is None else 请求['sessionMode']
        下一分叉=当前.允许分叉 if 请求.get('allowsFork') is None else 请求['allowsFork']
        if 有期限:
            if 请求['ttlMinutes'] is None:
                下一到期=None
            else:
                下一到期=时间文本工具.毫秒转Z结尾文本(所有者分享操作工具.现在毫秒()+请求['ttlMinutes']*60000)
        else:
            下一到期=当前.到期
        变了=下一档!=当前.会话模式 or 下一分叉!=当前.允许分叉 or 下一到期!=当前.到期

        #没变就只补执行层
        if not 变了:
            if not 自身.依赖['sourceConfined'](标识):
                自身.依赖['applySourceAccess'](当前,None,'mode')
            结果={'shareId':标识,'sessionMode':当前.会话模式,'allowsFork':当前.允许分叉}
            if 当前.到期 is not None:
                结果['expiresAt']=当前.到期
            return 结果

        #先落本地。写失败就还原
        下一=当前.复制()
        下一.到期=下一到期
        下一.会话模式=下一档
        下一.允许分叉=下一分叉
        下一.修订=当前.修订+1
        自身.依赖['ownerShares'][标识]=下一
        自身.依赖['accessChanged']()
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            自身.依赖['ownerShares'][标识]=当前
            所有者分享操作工具.失败('owner-state-unavailable','所有者状态文件无法写入')

        #重新注册。关分叉就撤回孩子
        隧道=自身.依赖['tunnel']
        隧道.发送({'type':'remove-share','shareId':标识})
        隧道.发送({'type':'add-share','share':隧道.分享规格(下一,自身.依赖['storedCredential']())})
        隧道.安排分享到期(下一)
        if not 下一分叉:
            自身.依赖['forks'].撤回分享(标识,时间文本工具.毫秒转Z结尾文本(所有者分享操作工具.现在毫秒()))
            自身.依赖['accessChanged']()
        自身.依赖['applySourceAccess'](下一,None,'mode')
        结果={'shareId':标识,'sessionMode':下一.会话模式,'allowsFork':下一.允许分叉}
        if 下一.到期 is not None:
            结果['expiresAt']=下一.到期
        return 结果

    def 设置能力(自身,请求:dict)->dict:
        '活的提议是权威。存好之后再让打开的快照重算'
        if 请求.get('shareId','')=='':
            所有者分享操作工具.失败('missing-share-id','setCapabilities 需要 shareId')
        当前=自身.依赖['ownerShares'].get(请求['shareId'])
        if 当前 is None:
            所有者分享操作工具.失败('share-not-found','share '+请求['shareId']+' is not published')
        收下=读查看者能力选择(所有者分享操作工具.声明能力(自身.依赖['viewerDeclarations']),请求.get('capabilities'))
        if isinstance(收下,能力不合法):
            所有者分享操作工具.失败('invalid-capabilities','capabilities 不是插件选择')
        if isinstance(收下,插件不认识):
            所有者分享操作工具.失败('unknown-plugin','没有插件在 '+收下.插件+' 下提供查看者端点')
        if isinstance(收下,端点未提供):
            所有者分享操作工具.失败('endpoint-not-offered',收下.插件+' does not offer '+收下.端点+' as '+收下.种类)
        下一=当前.复制()
        下一.查看者能力=None if 收下['selection'] is None else 收下['selection']
        下一.修订=当前.修订+1
        自身.依赖['ownerShares'][请求['shareId']]=下一
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            自身.依赖['ownerShares'][请求['shareId']]=当前
            所有者分享操作工具.失败('owner-state-unavailable','所有者状态文件无法写入')
        自身.依赖['accessChanged']()
        return {'shareId':请求['shareId'],'viewerCapabilities':[] if 下一.查看者能力 is None else 下一.查看者能力}

    def 能力(自身)->dict:
        '当前提议。声明本身不开放任何端点'
        return {'capabilities':所有者分享操作工具.声明能力(自身.依赖['viewerDeclarations'])}

    def 中继(自身)->dict:
        '所有者保存的地址。没保存时两个字段都没有'
        return 自身.依赖['relayState']()

    def 设置中继(自身,请求:dict)->dict:
        '地址变了就抬修订，让旧地址上开始的登录作废'
        先前=自身.依赖['effectiveRelay']()
        地址=请求['relayUrl'] if 'relayUrl' in 请求 else ''
        if 地址 is None or (isinstance(地址,str) and 地址.strip()==''):
            自身.依赖['selectRelayAddress'](None)
        else:
            try:
                规范=中继地址工具.规范化中继地址(地址.strip())
            except Exception:
                所有者分享操作工具.失败('invalid-relay-url','relayUrl 不是可用的基址')
            自身.依赖['selectRelayAddress'](规范)
        if 自身.依赖['effectiveRelay']()!=先前:
            自身.依赖['bumpRelayRevision']()
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            所有者分享操作工具.失败('owner-state-unavailable','所有者状态文件无法写入')
        return 自身.依赖['relayState']()

    def 身份(自身,请求:object)->object:
        '这个地址还没问过凭据支持时先问，再报告身份。凭据本身不进报告'
        隧道=自身.依赖['tunnel']
        指定=请求.get('relay') if isinstance(请求,dict) else None
        中继=自身.依赖['effectiveRelay']() if not isinstance(指定,str) or 指定=='' else 指定
        if 中继 is None:
            所有者分享操作工具.失败('relay-url-required','还没有保存 Liveshare 服务器地址；请先在分享对话框里保存一个')
        if not 所有者分享操作工具.是中继地址(中继):
            所有者分享操作工具.失败('invalid-relay',中继+' is not a usable Relay address')
        凭据=自身.依赖['storedCredential']()
        状态=隧道.所有者身份状态(中继,{},凭据)
        事实=隧道.事实(中继)
        if 事实.get('supportsCredentials') is None or 状态['state']!='verified':
            隧道.探测凭据支持(中继)
        return 隧道.所有者身份状态(中继,{},凭据)

    def 审计(自身,请求:dict)->dict:
        '成功的正文解析成记录。失败保留中继的状态和正文'
        分享=自身.依赖['ownerShares'].get(请求.get('shareId'))
        if 分享 is None:
            标识=请求.get('shareId')
            所有者分享操作工具.失败('share-not-found','share '+str(标识)+' is not published')
        路径='__liveshare/audit'
        分段=urlsplit(分享.中继+'/'+路径)
        查询=urlencode([('shareId',分享.分享标识)])
        网址=urlunsplit((分段.scheme,分段.netloc,分段.path,查询,''))
        try:
            import urllib.request
            要求=urllib.request.Request(网址,headers={'authorization':'Bearer '+分享.网关令牌})
            with urllib.request.urlopen(要求,timeout=30) as 中继应答:
                类型=中继应答.headers.get('content-type') or 'application/json; charset=utf-8'
                文本=中继应答.read().decode('utf-8')
                应答={'ok':200<=中继应答.status<300,'status':中继应答.status,'contentType':类型,'text':文本}
        except Exception as 错误:
            状态=getattr(错误,'code',None)
            if isinstance(状态,int) and 100<=状态<=599:
                类型='application/json; charset=utf-8'
                try:
                    文本=错误.read().decode('utf-8')
                except Exception:
                    文本=''
                应答={'ok':False,'status':状态,'contentType':类型,'text':文本}
            else:
                应答={'ok':False,'status':502,'contentType':'application/json; charset=utf-8','text':json.dumps({'error':'relay-unavailable'})}
        审计=None
        if 应答['ok']:
            正文=应答['text']
            if 正文!='':
                try:
                    解析=json.loads(正文)
                except ValueError:
                    解析=None
                if 解析 is not None and 线路json工具.是记录(解析) and isinstance(解析.get('events'),list):
                    事件=[]
                    审计坏=False
                    for 事件项 in 解析['events']:
                        if not 线路json工具.是记录(事件项) or not isinstance(事件项.get('id'),str) or not isinstance(事件项.get('action'),str) or not isinstance(事件项.get('createdAt'),str):
                            审计坏=True
                            break
                        if 'detail' in 事件项 and 事件项['detail'] is not None and not json值工具.是否json值(事件项['detail']):
                            审计坏=True
                            break
                        一行={'id':事件项['id'],'action':事件项['action'],'createdAt':事件项['createdAt']}
                        if isinstance(事件项.get('actor'),str):
                            一行['actor']=事件项['actor']
                        if 'detail' in 事件项 and 事件项['detail'] is not None:
                            一行['detail']=事件项['detail']
                        事件.append(一行)
                    if 审计坏 is not True:
                        审计={'events':事件}
        if 审计 is not None:
            return 审计
        所有者分享操作工具.失败('audit-unavailable',分享.中继+' 的审计不可用')

    def 测试中继(自身)->dict:
        '匿名看这个地址答不答应。没有地址就说明还没保存'
        自身.依赖['tunnel'].冲掉待删除(等待=False)
        地址=自身.依赖['effectiveRelay']()
        if 地址 is None:
            return {'ok':False,'httpReachable':False,'blocking':True,'error':'还没有保存 Liveshare 服务器地址'}
        return 自身.依赖['tunnel'].探测连通(中继地址工具.规范化中继地址(地址))

    def 测试发布(自身,请求:dict)->dict:
        '用一次性注册问中继认不认这份凭据，问完就撤'
        if 请求.get('sessionId','')=='':
            所有者分享操作工具.失败('missing-session-id','testPublish 需要 sessionId')
        地址=自身.依赖['effectiveRelay']()
        if 地址 is None:
            return {'ok':False,'blocking':True,'error':'还没有保存 Liveshare 服务器地址'}
        中继=中继地址工具.规范化中继地址(地址)
        凭据=自身.依赖['storedCredential']()
        隧道=自身.依赖['tunnel']
        if 隧道.凭据用于中继(中继,凭据) is None:
            return {'ok':False,'blocking':True,'error':中继+'：没有为这个地址保存已验证的所有者凭据'}
        规格=隧道.分享规格(持久分享(
            '',请求['sessionId'],请求['sessionId'],'open',
            '',中继,线路json工具.编码base64网址(secrets.token_bytes(32)),[],1,'',False,'view',False,
        ),凭据)
        return 隧道.探测发布(中继,规格)
