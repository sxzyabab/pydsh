'liveshareShares 背后的十二项所有者操作。失败用 liveshareShares/ 码并入文本'
import secrets
from urllib.parse import quote
from .....基础设施.通用工具 import 是否正安全整数
from .....基础设施.通用工具 import 当前毫秒
from .....工具.时间 import 毫秒转Z结尾文本
from ..线路json import 编码base64网址
from ..隧道与中继.中继地址 import 规范化中继地址
from ..查看者.查看者能力选择 import 读查看者能力选择,能力不合法,插件不认识,端点未提供
from .分享审计 import 经分享读中继,读分享审计
from .所有者分享视图 import 所有者分享视图
__all__=['创建所有者分享操作','最长分享分钟']

最长分享分钟=7*24*60
组件安全="-_.!~*'()"

def 现在毫秒():
    '当前纪元毫秒'
    return 当前毫秒()

def 失败(码,消息):
    '抛一条带稳定码文本的所有者操作失败'
    raise RuntimeError(消息+' (liveshareShares/'+码+')')

def 是中继地址(地址):
    '能规范化才算能用'
    try:
        规范化中继地址(地址)
        return True
    except Exception:
        return False

def 声明能力(声明):
    '中文方法或上游英文方法'
    方法=getattr(声明,'列出已声明能力',None)
    if 方法 is None:
        方法=声明.declaredCapabilities
    return 方法()

def 创建所有者分享操作(依赖):
    '给服务面的那一份操作'
    return 所有者分享操作(依赖)

class 所有者分享操作:
    '每一项操作自己排副作用的次序'
    def __init__(自身,依赖):
        '记下这份宿主的分享表、中继权威和工人通道'
        自身.依赖=依赖

    def 创建(自身,请求):
        '先要地址和凭据，注册落定之后才写入，写入成功才装执行层'
        #没有会话、地址或凭据就失败
        if 请求.get('sessionId','')=='':
            失败('missing-session-id','create 需要 sessionId')
        标题=请求['sessionId'] if not isinstance(请求.get('sessionTitle'),str) or 请求['sessionTitle']=='' else 请求['sessionTitle']
        访问模式=请求['accessMode'] if 'accessMode' in 请求 and 请求['accessMode'] is not None else 'open'
        地址=自身.依赖['effectiveRelay']()
        if 地址 is None:
            失败('relay-url-required','还没有保存 Liveshare 服务器地址；请先在分享对话框里保存一个')
        中继=规范化中继地址(地址)
        凭据=自身.依赖['storedCredential']()
        隧道=自身.依赖['tunnel']
        if 隧道.凭据用于中继(中继,凭据) is None:
            身份=隧道.所有者身份状态(中继,{},凭据)
            if 身份['state']=='relay-unsupported':
                失败('relay-upgrade-required',中继+' 不绑定所有者身份')
            失败('owner-login-required','没有为 '+中继+' 保存已验证的所有者凭据')

        #期限、名单和草稿
        if 'ttlMinutes' in 请求:
            分钟=请求['ttlMinutes']
            if not 是否正安全整数(分钟) or 分钟>最长分享分钟:
                失败('invalid-ttl','ttlMinutes 超出允许范围')
        else:
            分钟=None
        到期=None if 分钟 is None else 毫秒转Z结尾文本(现在毫秒()+分钟*60000)
        请求主体=请求['allowedSubjectIds'] if isinstance(请求.get('allowedSubjectIds'),list) else []
        档位=请求['sessionMode'] if 'sessionMode' in 请求 and 请求['sessionMode'] is not None else 'view'
        允许分叉=请求.get('allowsFork') is True
        主体=list(dict.fromkeys(list(自身.依赖['allowedSubjectIds'])+list(请求主体)))
        分享标识=编码base64网址(secrets.token_bytes(9))
        令牌=编码base64网址(secrets.token_bytes(32))
        草稿={
            'shareId':分享标识,'sessionId':请求['sessionId'],'sessionTitle':标题,'accessMode':访问模式,
            'relay':中继,'gatewayToken':令牌,'allowedSubjectIds':主体,'allowsFork':允许分叉,'sessionMode':档位,
        }
        if 到期 is not None:
            草稿['expiresAt']=到期
        访问={
            'mode':访问模式,'selected':[],
            'deploymentAllowedSubjectIds':list(自身.依赖['allowedSubjectIds']),
            'shareAllowedSubjectIds':主体,
            'broadenedByDeploymentSubjects':len(自身.依赖['allowedSubjectIds'])>0,
            'identityKeyAcl':True,
        }

        #中继认下之后才写入。写失败就撤注册
        等待=隧道.等待分享(分享标识,15000)
        隧道.发送({'type':'add-share','share':隧道.分享规格(草稿,凭据)})
        结果=等待()
        if not 结果['ok']:
            隧道.发送({'type':'remove-share','shareId':分享标识})
            失败('relay-unavailable',结果.get('error') or 'relay-unavailable')
        创建于=毫秒转Z结尾文本(现在毫秒())
        链接=中继+'/?shareId='+quote(分享标识,safe=组件安全)
        记录={
            'shareId':分享标识,'sessionId':请求['sessionId'],'sessionTitle':标题,'accessMode':访问模式,
            'link':链接,'relay':中继,'gatewayToken':令牌,'allowedSubjectIds':主体,'access':访问,
            'revision':1,'createdAt':创建于,'allowsFork':允许分叉,'sessionMode':档位,'online':True,
        }
        if 到期 is not None:
            记录['expiresAt']=到期
        自身.依赖['ownerShares'][分享标识]=记录
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            del 自身.依赖['ownerShares'][分享标识]
            隧道.清除分享到期(分享标识)
            隧道.发送({'type':'remove-share','shareId':分享标识})
            失败('owner-state-unavailable','所有者状态文件无法写入')

        #写入成功才安排到期并装执行层
        隧道.安排分享到期(自身.依赖['ownerShares'][分享标识])
        自身.依赖['applySourceAccess'](自身.依赖['ownerShares'][分享标识],None,'publish')
        return {'link':链接,'shareId':分享标识,'sessionId':请求['sessionId'],'sessionMode':档位,'access':访问}

    def 列表(自身):
        '先对齐标题和欠下的删除，再按中继权威组装列表'
        隧道=自身.依赖['tunnel']
        隧道.调和分享标题()
        隧道.冲掉待删除(等待=False)
        视图=[]
        有变=False
        for 分享 in list(自身.依赖['ownerShares'].values()):
            自身.依赖['relay'].读中继权威(分享)
            下一=自身.依赖['ownerShares'].get(分享['shareId'])
            if 下一 is None:
                continue
            if 下一 is not 分享:
                有变=True
            视图.append(所有者分享视图(下一))
        if 有变:
            try:
                自身.依赖['persistOwnerState']()
            except Exception:
                失败('owner-state-unavailable','所有者状态文件无法写入')
        return {'shares':视图}

    def 停止(自身,请求):
        '先拆本地，持久化成功之后才删中继上的行'
        分享=自身.依赖['ownerShares'].get(请求.get('shareId'))
        if 分享 is None:
            标识=请求.get('shareId')
            失败('share-not-found','share '+str(标识)+' is not published')
        标识=分享['shareId']
        隧道=自身.依赖['tunnel']
        隧道.发送({'type':'remove-share','shareId':标识})
        自身.依赖['viewerRead'].关闭分享(标识)
        自身.依赖['forks'].撤回分享(标识,毫秒转Z结尾文本(现在毫秒()))
        del 自身.依赖['ownerShares'][标识]
        自身.依赖['reconcileSourceAccess'](分享['sessionId'])
        自身.依赖['accessChanged']()
        隧道.清除分享到期(标识)
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            失败('owner-state-unavailable','所有者状态文件无法写入')
        已删=隧道.删除中继行(分享['relay'],标识,分享['gatewayToken'])
        if not 已删:
            自身.依赖['pendingRemovals'][标识]={'relay':分享['relay'],'shareId':标识,'gatewayToken':分享['gatewayToken']}
            try:
                自身.依赖['persistOwnerState']()
            except Exception:
                失败('owner-state-unavailable','所有者状态文件无法写入')
            隧道.安排待删除重试()
            return {'ok':True,'relay':'unreachable'}
        return {'ok':True}

    def 更新权限(自身,请求):
        '先落本地记录，再重新注册，最后重装执行层'
        #缺标识、缺变更、期限非法或分享不在
        if 请求.get('shareId','')=='':
            失败('missing-share-id','updatePermissions 需要 shareId')
        有期限='ttlMinutes' in 请求
        if 'sessionMode' not in 请求 and 'allowsFork' not in 请求 and not 有期限:
            失败('missing-permission','updatePermissions 需要权限或有效期的变更')
        if 有期限 and 请求['ttlMinutes'] is not None:
            分钟=请求['ttlMinutes']
            if not 是否正安全整数(分钟) or 分钟>最长分享分钟:
                失败('invalid-ttl','ttlMinutes 超出允许范围')
        当前=自身.依赖['ownerShares'].get(请求['shareId'])
        if 当前 is None:
            失败('share-not-found','share '+请求['shareId']+' is not published')
        标识=请求['shareId']
        下一档=当前['sessionMode'] if 请求.get('sessionMode') is None else 请求['sessionMode']
        下一分叉=当前['allowsFork'] if 请求.get('allowsFork') is None else 请求['allowsFork']
        if 有期限:
            if 请求['ttlMinutes'] is None:
                下一到期=None
            else:
                下一到期=毫秒转Z结尾文本(现在毫秒()+请求['ttlMinutes']*60000)
        else:
            下一到期=当前.get('expiresAt')
        变了=下一档!=当前['sessionMode'] or 下一分叉!=当前['allowsFork'] or 下一到期!=当前.get('expiresAt')

        #没变就只补执行层
        if not 变了:
            if not 自身.依赖['sourceConfined'](标识):
                自身.依赖['applySourceAccess'](当前,None,'mode')
            结果={'shareId':标识,'sessionMode':当前['sessionMode'],'allowsFork':当前['allowsFork']}
            if 当前.get('expiresAt') is not None:
                结果['expiresAt']=当前['expiresAt']
            return 结果

        #先落本地。写失败就还原
        下一=dict(当前)
        下一.pop('expiresAt',None)
        下一['sessionMode']=下一档
        下一['allowsFork']=下一分叉
        下一['revision']=当前['revision']+1
        if 下一到期 is not None:
            下一['expiresAt']=下一到期
        自身.依赖['ownerShares'][标识]=下一
        自身.依赖['accessChanged']()
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            自身.依赖['ownerShares'][标识]=当前
            失败('owner-state-unavailable','所有者状态文件无法写入')

        #重新注册。关分叉就撤回孩子
        隧道=自身.依赖['tunnel']
        隧道.发送({'type':'remove-share','shareId':标识})
        隧道.发送({'type':'add-share','share':隧道.分享规格(下一,自身.依赖['storedCredential']())})
        隧道.安排分享到期(下一)
        if not 下一分叉:
            自身.依赖['forks'].撤回分享(标识,毫秒转Z结尾文本(现在毫秒()))
            自身.依赖['accessChanged']()
        自身.依赖['applySourceAccess'](下一,None,'mode')
        结果={'shareId':标识,'sessionMode':下一['sessionMode'],'allowsFork':下一['allowsFork']}
        if 下一.get('expiresAt') is not None:
            结果['expiresAt']=下一['expiresAt']
        return 结果

    def 设置能力(自身,请求):
        '活的提议是权威。存好之后再让打开的快照重算'
        if 请求.get('shareId','')=='':
            失败('missing-share-id','setCapabilities 需要 shareId')
        当前=自身.依赖['ownerShares'].get(请求['shareId'])
        if 当前 is None:
            失败('share-not-found','share '+请求['shareId']+' is not published')
        收下=读查看者能力选择(声明能力(自身.依赖['viewerDeclarations']),请求.get('capabilities'))
        if isinstance(收下,能力不合法):
            失败('invalid-capabilities','capabilities 不是插件选择')
        if isinstance(收下,插件不认识):
            失败('unknown-plugin','没有插件在 '+收下.插件+' 下提供查看者端点')
        if isinstance(收下,端点未提供):
            失败('endpoint-not-offered',收下.插件+' does not offer '+收下.端点+' as '+收下.种类)
        下一=dict(当前)
        下一.pop('viewerCapabilities',None)
        if 收下['selection'] is not None:
            下一['viewerCapabilities']=收下['selection']
        下一['revision']=当前['revision']+1
        自身.依赖['ownerShares'][请求['shareId']]=下一
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            自身.依赖['ownerShares'][请求['shareId']]=当前
            失败('owner-state-unavailable','所有者状态文件无法写入')
        自身.依赖['accessChanged']()
        return {'shareId':请求['shareId'],'viewerCapabilities':下一.get('viewerCapabilities') or []}

    def 能力(自身):
        '当前提议。声明本身不开放任何端点'
        return {'capabilities':声明能力(自身.依赖['viewerDeclarations'])}

    def 中继(自身):
        '所有者保存的地址。没保存时两个字段都没有'
        return 自身.依赖['relayState']()

    def 设置中继(自身,请求):
        '地址变了就抬修订，让旧地址上开始的登录作废'
        先前=自身.依赖['effectiveRelay']()
        地址=请求['relayUrl'] if 'relayUrl' in 请求 else ''
        if 地址 is None or (isinstance(地址,str) and 地址.strip()==''):
            自身.依赖['selectRelayAddress'](None)
        else:
            try:
                规范=规范化中继地址(地址.strip())
            except Exception:
                失败('invalid-relay-url','relayUrl 不是可用的基址')
            自身.依赖['selectRelayAddress'](规范)
        if 自身.依赖['effectiveRelay']()!=先前:
            自身.依赖['bumpRelayRevision']()
        try:
            自身.依赖['persistOwnerState']()
        except Exception:
            失败('owner-state-unavailable','所有者状态文件无法写入')
        return 自身.依赖['relayState']()

    def 身份(自身,请求):
        '这个地址还没问过凭据支持时先问，再报告身份。凭据本身不进报告'
        隧道=自身.依赖['tunnel']
        指定=请求.get('relay') if isinstance(请求,dict) else None
        中继=自身.依赖['effectiveRelay']() if not isinstance(指定,str) or 指定=='' else 指定
        if 中继 is None:
            失败('relay-url-required','还没有保存 Liveshare 服务器地址；请先在分享对话框里保存一个')
        if not 是中继地址(中继):
            失败('invalid-relay',中继+' is not a usable Relay address')
        凭据=自身.依赖['storedCredential']()
        状态=隧道.所有者身份状态(中继,{},凭据)
        事实=隧道.事实(中继)
        if 事实.get('supportsCredentials') is None or 状态['state']!='verified':
            隧道.探测凭据支持(中继)
        return 隧道.所有者身份状态(中继,{},凭据)

    def 审计(自身,请求):
        '成功的正文解析成记录。失败保留中继的状态和正文'
        分享=自身.依赖['ownerShares'].get(请求.get('shareId'))
        if 分享 is None:
            标识=请求.get('shareId')
            失败('share-not-found','share '+str(标识)+' is not published')
        应答=经分享读中继(分享,'__liveshare/audit')
        审计=读分享审计(应答['text']) if 应答['ok'] else None
        if 审计 is not None:
            return 审计
        失败('audit-unavailable',分享['relay']+' 的审计不可用')

    def 测试中继(自身):
        '匿名看这个地址答不答应。没有地址就说明还没保存'
        自身.依赖['tunnel'].冲掉待删除(等待=False)
        地址=自身.依赖['effectiveRelay']()
        if 地址 is None:
            return {'ok':False,'httpReachable':False,'blocking':True,'error':'还没有保存 Liveshare 服务器地址'}
        return 自身.依赖['tunnel'].探测连通(规范化中继地址(地址))

    def 测试发布(自身,请求):
        '用一次性注册问中继认不认这份凭据，问完就撤'
        if 请求.get('sessionId','')=='':
            失败('missing-session-id','testPublish 需要 sessionId')
        地址=自身.依赖['effectiveRelay']()
        if 地址 is None:
            return {'ok':False,'blocking':True,'error':'还没有保存 Liveshare 服务器地址'}
        中继=规范化中继地址(地址)
        凭据=自身.依赖['storedCredential']()
        隧道=自身.依赖['tunnel']
        if 隧道.凭据用于中继(中继,凭据) is None:
            return {'ok':False,'blocking':True,'error':中继+'：没有为这个地址保存已验证的所有者凭据'}
        规格=隧道.分享规格({
            'shareId':'','sessionId':请求['sessionId'],'sessionTitle':请求['sessionId'],
            'accessMode':'open','relay':中继,'gatewayToken':编码base64网址(secrets.token_bytes(32)),
            'allowedSubjectIds':[],'allowsFork':False,'sessionMode':'view',
        },凭据)
        return 隧道.探测发布(中继,规格)
