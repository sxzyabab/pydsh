'所有者页面还在直接调用的四条同源登录路由'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy import urllib.request
lazy from .所有者授权 import 所有者授权网址,授权失败,来源不符,中继已变,实例已变
lazy from .所有者凭据文件 import 所有者凭据工具,所有者凭据
lazy from ..线路json import 线路json工具
lazy from .....工具.时间 import 时间文本工具
__all__=['登记所有者http路由']

class 凭据不符:
    '这次登录操作已经不是当前这一次'

class 凭据不可用:
    '凭据写不进本机文件'

def 凭据失败码(失败:object)->str:
    '存凭据失败写成 HTTP error。码只在这里出现'
    if isinstance(失败,凭据不符):
        return 'owner-login-mismatch'
    if isinstance(失败,凭据不可用):
        return 'owner-credential-unavailable'
    raise KeyError('没有登记凭据失败：'+type(失败).__name__)

def 登录失败码(拒绝:object)->str:
    '来源、地址或实例对不上都是 mismatch。其余过期'
    if isinstance(拒绝,(来源不符,中继已变,实例已变)):
        return 'owner-login-mismatch'
    return 'owner-login-expired'

def 登记所有者http路由(依赖:dict):
    '开始、兑换、取消，以及浏览器直接交凭据'
    网页=依赖['webServer']
    隧道=依赖['tunnel']

    def 存凭据(操作:dict,凭据:str)->object:
        if not 依赖['ownerOperationCurrent'](操作):
            return 凭据不符()
        中继=操作['relay']
        if 中继 is None:
            return 凭据不符()
        持有=依赖['storedCredential']()
        先前=持有.到期 if 持有 is not None and 持有.中继==中继 else None
        分隔点=凭据.rfind('.')
        解出=None
        if 分隔点>0:
            try:
                载荷=json.loads(线路json工具.解码base64网址(凭据[:分隔点]).decode('utf-8'))
            except (ValueError,UnicodeError):
                载荷=None
            if isinstance(载荷,dict):
                解出={}
                到期=载荷.get('expiresAt')
                if isinstance(到期,(int,float)) and not isinstance(到期,bool):
                    解出['expiresAt']=时间文本工具.毫秒转Z结尾文本(到期)
                if isinstance(载荷.get('displayName'),str) and 载荷['displayName']!='':
                    解出['displayName']=载荷['displayName']
                if isinstance(载荷.get('subjectId'),str) and 载荷['subjectId']!='':
                    解出['subjectId']=载荷['subjectId']
                if isinstance(载荷.get('avatarUrl'),str) and 载荷['avatarUrl']!='':
                    解出['avatarUrl']=载荷['avatarUrl']
        提交=所有者凭据(
            中继,凭据,
            None if 解出 is None else 解出.get('expiresAt'),
            None if 解出 is None else 解出.get('displayName'),
            None if 解出 is None else 解出.get('subjectId'),
            None if 解出 is None else 解出.get('avatarUrl'),
        )
        try:
            所有者凭据工具.保存所有者凭据(依赖['ownerCredentialFile'],提交)
        except Exception:
            return 凭据不可用()
        依赖['setStoredCredential'](提交)
        隧道['事实'](中继).pop('claim',None)
        隧道['探测凭据支持'](中继)
        认领=隧道['认领已有分享'](中继,隧道['凭据用于中继'](中继,提交))
        隧道['重新注册离线'](中继,提交)
        之后=依赖['storedCredential']()
        有效=之后 if 之后 is not None and 之后.凭据==提交.凭据 else 提交
        if not 依赖['disposed']() and 依赖['storedCredential']()==有效:
            隧道['事实'](中继)['claim']=认领
        续期=先前 is None or (有效.到期 is not None and 有效.到期>先前)
        return {'ok':True,'status':隧道['所有者身份状态'](中继,{'renewed':续期,'claim':认领},有效)}

    def 交凭据(请求:object)->object:
        操作=依赖['captureOwnerOperation']()
        输入=线路json工具.读json正文(请求)
        if not 线路json工具.是记录(输入) or not isinstance(输入.get('credential'),str) or 输入['credential']=='':
            return 线路json工具.构造json响应({'error':'invalid-credential'},400)
        存下=存凭据(操作,输入['credential'])
        if isinstance(存下,dict) and 存下.get('ok'):
            return 线路json工具.构造json响应(存下['status'],200)
        状态=403 if isinstance(存下,凭据不符) else 500
        return 线路json工具.构造json响应({'error':凭据失败码(存下)},状态)

    def 登记(路径:str,处理:可调用):
        def 取值(请求:object)->object:
            输入=线路json工具.读json正文(请求)
            if not 线路json工具.是记录(输入):
                return 线路json工具.构造json响应({'error':'invalid-json'},400)
            return 处理(输入,请求)
        网页.登记获取({'path':路径,'methods':['POST'],'requestBody':'buffered','fetch':取值})

    网页.登记获取({'path':'/api/liveshare.ownerCredential','methods':['POST'],'requestBody':'buffered','fetch':交凭据})

    def 开始(请求:object)->object:
        来源=请求.headers.get('origin')
        if not isinstance(来源,str) or 来源=='':
            return 线路json工具.构造json响应({'error':'owner-login-unavailable','reason':'origin-required'},400)
        操作=依赖['captureOwnerOperation']()
        中继=操作['relay']
        if 中继 is None:
            return 线路json工具.构造json响应({'error':'owner-login-unavailable','reason':'relay-required'},409)
        if 隧道['事实'](中继).get('supportsCredentials') is None:
            隧道['探测凭据支持'](中继)
        if not 依赖['ownerOperationCurrent'](操作):
            return 线路json工具.构造json响应({'error':'owner-login-mismatch'},403)
        if 隧道['事实'](中继).get('supportsCredentials') is False:
            return 线路json工具.构造json响应({'error':'owner-login-unavailable','reason':'relay-upgrade-required'},409)
        事务=依赖['ownerAuthorizations'].开始({'relay':中继,'instanceKey':操作['instanceKey'],'origin':来源})
        from urllib.parse import urlsplit
        return 线路json工具.构造json响应({
            'state':事务['state'],
            'expiresAt':时间文本工具.毫秒转Z结尾文本(事务['expiresAt']),
            'messageOrigin':urlsplit(中继).scheme+'://'+urlsplit(中继).netloc,
            'authorizeUrl':所有者授权网址({
                'relay':中继,'state':事务['state'],'challenge':事务['challenge'],
                'instanceKey':事务['instanceKey'],'origin':来源,
            }),
        },200)

    网页.登记获取({'path':'/api/liveshare.ownerLoginStart','methods':['POST'],'requestBody':'buffered','fetch':开始})

    def 兑换(输入:dict,请求:object)->object:
        #状态或登录码空，或这次操作已经对不上
        状态=输入['state'] if isinstance(输入.get('state'),str) else ''
        登录码=输入['code'] if isinstance(输入.get('code'),str) else ''
        if 状态=='' or 登录码=='':
            return 线路json工具.构造json响应({'error':'invalid-completion'},400)
        操作=依赖['captureOwnerOperation']()
        中继=操作['relay']
        if 中继 is None:
            return 线路json工具.构造json响应({'error':'owner-login-mismatch'},403)
        来源=请求.headers.get('origin')
        结果=依赖['ownerAuthorizations'].完成({
            'state':状态,'origin':来源,'relay':中继,'instanceKey':操作['instanceKey'],
        })
        if isinstance(结果,授权失败):
            return 线路json工具.构造json响应({'error':登录失败码(结果)},403)

        #用登录码向中继换凭据
        try:
            要求=urllib.request.Request(
                结果['completed']['relay']+'/__liveshare/owner-credential',
                data=json.dumps({
                    'code':登录码,'code_verifier':结果['completed']['verifier'],
                    'instanceKey':结果['completed']['instanceKey'],
                }).encode('utf-8'),
                headers={'content-type':'application/json'},
                method='POST',
            )
            with urllib.request.urlopen(要求,timeout=10) as 应答:
                回答=json.loads(应答.read().decode('utf-8') or '{}')
        except Exception:
            return 线路json工具.构造json响应({'error':'owner-login-failed'},502)

        #操作已换，或中继没给凭据
        if not 依赖['ownerOperationCurrent'](操作):
            return 线路json工具.构造json响应({'error':'owner-login-mismatch'},403)
        if not isinstance(回答,dict) or not isinstance(回答.get('credential'),str) or 回答['credential']=='':
            原因=回答.get('error') if isinstance(回答,dict) and isinstance(回答.get('error'),str) else None
            体={'error':'owner-login-replayed' if 原因=='code-replayed' else 'owner-login-failed'}
            if 原因 is not None:
                体['reason']=原因
            return 线路json工具.构造json响应(体,502)

        #存下凭据并回报身份
        存下=存凭据(操作,回答['credential'])
        if isinstance(存下,dict) and 存下.get('ok'):
            return 线路json工具.构造json响应(存下['status'],200)
        return 线路json工具.构造json响应({'error':凭据失败码(存下)},500)

    def 取消(输入:dict,请求:object)->object:
        状态=输入['state'] if isinstance(输入.get('state'),str) else ''
        if 状态=='':
            return 线路json工具.构造json响应({'error':'invalid-cancel'},400)
        return 线路json工具.构造json响应({'cancelled':False},200)

    登记('/api/liveshare.ownerLoginRedeem',兑换)
    登记('/api/liveshare.ownerLoginCancel',取消)
