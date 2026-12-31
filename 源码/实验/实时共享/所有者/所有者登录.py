'所有者在即将分享的这一页上登录。页面不留凭据'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy import threading
lazy from ....基础设施.通用工具 import 当前毫秒
lazy import urllib.error
lazy import urllib.request
lazy from datetime import datetime
lazy from urllib.parse import urlsplit
lazy from .所有者路由 import 所有者路由
lazy from .所有者身份 import 读所有者身份
__all__=['所有者登录码类型','所有者登录确认类型','读所有者登录失败','读所有者登录码','宿主所有者登录','开始所有者登录']

所有者登录码类型='liveshare-auth-code'
所有者登录确认类型='liveshare-auth-ack'
开始路由=所有者路由['ownerLoginStart']
兑换路由=所有者路由['ownerLoginRedeem']
取消路由=所有者路由['ownerLoginCancel']
class 登录失败:
    '一次所有者登录没有完成'

class 登录已取消(登录失败):
    '人关掉了登录'

class 登录已过期(登录失败):
    '票过期了'

class 登录不符(登录失败):
    '中继、来源或实例对不上'

class 登录重放(登录失败):
    '这张票已经用过'

class 登录不可用(登录失败):
    '宿主或中继现在做不了登录'

class 登录被拦(登录失败):
    '浏览器拦住了登录窗口'

class 登录未完成(登录失败):
    '兑换没有得到已验证身份'

失败码=frozendict({
    'owner-login-cancelled':登录已取消,
    'owner-login-expired':登录已过期,
    'owner-login-mismatch':登录不符,
    'owner-login-replayed':登录重放,
    'owner-login-unavailable':登录不可用,
    'owner-login-failed':登录未完成,
})


def 读文本(来源:object,字段名:str)->str|None:
    '非空字符串才算数'
    if not isinstance(来源,dict):
        return None
    文本=来源.get(字段名)
    if isinstance(文本,str) and 文本!='':
        return 文本
    return None


def 读记录(原文:object)->dict|None:
    '不是对象就没有'
    if isinstance(原文,dict):
        return 原文
    return None


def 事件字段(事件:object,字段名:str)->object:
    '消息事件上的字段'
    if isinstance(事件,dict):
        return 事件.get(字段名)
    return getattr(事件,字段名,None)


def 读所有者登录失败(原文:object)->object:
    '只认宿主报过的失败码'
    记录体=读记录(原文)
    if 记录体 is None:
        return None
    错误代号=记录体.get('error')
    if not isinstance(错误代号,str):
        return None
    种类=失败码.get(错误代号)
    if 种类 is None:
        return None
    return 种类()


def 读所有者登录码(事件:object,预期:object)->dict|None:
    '来源、弹窗、类型、state 必须全中。否则当没这回事'
    if not isinstance(预期,dict):
        return None
    来源=预期.get('origin') or ''
    if 来源=='' or 来源=='*':
        return None
    if 事件字段(事件,'origin')!=来源:
        return None
    来源窗=预期.get('source')
    if 来源窗 is None:
        return None
    if 事件字段(事件,'source') is not 来源窗:
        return None
    数据=事件字段(事件,'data')
    if not isinstance(数据,dict):
        return None
    if 数据.get('type')!=所有者登录码类型:
        return None
    状态=数据.get('state')
    if not isinstance(状态,str) or 状态=='' or 状态!=预期.get('state'):
        return None
    登录码=数据.get('code')
    if not isinstance(登录码,str) or 登录码=='':
        return None
    return {'code':登录码,'state':状态}


def 读登录地址(原文:object)->str|None:
    '只打开 http 或 https'
    if not isinstance(原文,str) or 原文=='':
        return None
    try:
        网址分段=urlsplit(原文)
    except ValueError:
        return None
    if 网址分段.scheme not in ('http','https') or 网址分段.netloc=='':
        return None
    return 原文


def 页面来源(窗口:object)->str:
    '这一页的 origin。没有就空'
    位置=getattr(窗口,'location',None)
    if isinstance(位置,dict):
        return 位置.get('origin') or ''
    if 位置 is None:
        return ''
    return getattr(位置,'origin','') or ''


def 绝对地址(窗口:object,路径:str)->str:
    '相对路由补上这一页的来源'
    if 路径.startswith('http://') or 路径.startswith('https://'):
        return 路径
    来源=页面来源(窗口)
    if 路径.startswith('/'):
        return 来源+路径
    if 来源=='':
        return 路径
    return 来源+'/'+路径


def 同源提交(窗口:object,路径:str,正文:object=None)->dict:
    'POST 到这一页自己的宿主，读 JSON。没有正文也读'
    数据=None if 正文 is None else json.dumps(正文).encode('utf-8')
    要求=urllib.request.Request(
        绝对地址(窗口,路径),data=数据,method='POST',
        headers={'content-type':'application/json','accept':'application/json'},
    )
    try:
        应答=urllib.request.urlopen(要求,timeout=30)
        状态=getattr(应答,'status',200)
        原始=应答.read()
        应答.close()
    except urllib.error.HTTPError as 拒绝:
        状态=拒绝.code
        原始=拒绝.read()
    if not 原始:
        return {'status':状态,'value':None}
    try:
        解析体=json.loads(原始.decode('utf-8'))
    except Exception:
        解析体=None
    return {'status':状态,'value':解析体}


def 宿主所有者登录(窗口:object,中继:str,请求:可调用|None=None)->dict:
    '一次登录提交给自己的宿主。中继地址用来核对兑换结果'

    def 提交(路径:str,正文:object=None)->object:
        '走传入的请求，否则走同源 POST'
        if callable(请求):
            return 请求(路径,正文)
        return 同源提交(窗口,路径,正文)

    def 开始()->dict:
        '向宿主要一张票。用不了的票直接拒绝'
        try:
            应答=提交(开始路由)
        except Exception:
            return {'ok':False,'reason':登录不可用()}
        记录体=读记录(应答.get('value'))
        if 记录体 is None or 应答.get('status')!=200:
            return {'ok':False,'reason':读所有者登录失败(应答.get('value')) or 登录不可用()}
        授权=读登录地址(读文本(记录体,'authorizeUrl'))
        状态=读文本(记录体,'state')
        消息来源=读文本(记录体,'messageOrigin')
        到期=读文本(记录体,'expiresAt')
        if 授权 is None or 状态 is None or 消息来源 is None or 消息来源=='*':
            return {'ok':False,'reason':登录不可用()}
        票={'authorizeUrl':授权,'state':状态,'messageOrigin':消息来源}
        if 到期 is not None:
            票['expiresAt']=到期
        return {'ok':True,'value':票}

    def 兑换(登录码:str,状态:str)->dict:
        '只接受这一台中继上的 verified'
        try:
            应答=提交(兑换路由,{'code':登录码,'state':状态})
        except Exception:
            return {'ok':False,'reason':登录不可用()}
        if 应答.get('status')!=200:
            return {'ok':False,'reason':读所有者登录失败(应答.get('value')) or 登录未完成()}
        报出=读文本(读记录(应答.get('value')) or {},'relay')
        if 报出 is None:
            return {'ok':False,'reason':登录未完成()}
        if 报出!=中继:
            return {'ok':False,'reason':登录不符()}
        身份=读所有者身份(应答.get('value'),中继)
        if 身份.get('state')!='verified':
            return {'ok':False,'reason':登录未完成()}
        return {'ok':True,'value':身份}

    def 取消(状态:str):
        '剩下的事务过期即可。这一页没有别的事'
        try:
            提交(取消路由,{'state':状态})
        except Exception:#过期只是尽力
            pass

    return {'start':开始,'redeem':兑换,'cancel':取消}


def 获取方法(宿主:object,方法名:str)->object:
    '字典或对象上的登录方法'
    if isinstance(宿主,dict):
        return 宿主[方法名]
    return getattr(宿主,方法名)


def 解析时刻(文本:str)->float:
    'ISO 时间转毫秒。解析不了就是 nan'
    try:
        时刻=datetime.fromisoformat(文本.replace('Z','+00:00'))
    except ValueError:
        return float('nan')
    return 时刻.timestamp()*1000


def 写地址(弹窗:object,网址:str):
    '把预留窗口导航到宿主给的登录地址'
    位置=弹窗.location
    if isinstance(位置,dict):
        位置['href']=网址
        return
    位置.href=网址


def 开始所有者登录(选项:dict)->dict|None:
    '先占住弹窗，再向宿主要票，然后等那一页交回一次性码'
    宿主=选项['host']
    页面=选项['page']
    报告=选项['report']
    现在=选项.get('now')
    if not callable(现在):
        def 现在()->int|float:
            '当前毫秒'
            return 当前毫秒()
    盒={'票':None,'停':None,'完了':False,'等':False}

    def 丢掉(状态:str|None):
        '结束的尝试把事务交还给宿主'
        if 状态 is None:
            return

        def 送出取消():
            '不挡住这一页'
            try:
                获取方法(宿主,'cancel')(状态)
            except Exception:
                return

        线程=threading.Thread(target=送出取消)
        线程.daemon=True
        线程.start()

    def 结束(阶段:str,失败:object=None):
        '只收尾一次'
        if 盒['完了']:
            return
        盒['完了']=True
        盒['等']=False
        停止函数=盒['停']
        if callable(停止函数):
            停止函数()
        if 失败 is None:
            报告(阶段)
            return
        报告(阶段,失败)

    弹窗=页面.open('','liveshare-owner-login','popup=yes,width=520,height=720')
    if 弹窗 is None:
        报告('failed',登录被拦())
        return None

    def 关闭():
        '窗口已经没了就不用再关'
        try:
            弹窗.close()
        except Exception:
            return

    报告('opening')

    def 跑开始():
        '票到了才导航。取消赶在票之前就把迟到的票丢掉'
        开始结果=获取方法(宿主,'start')()
        if 开始结果.get('ok') is not True:
            关闭()
            结束('failed',开始结果.get('reason'))
            return
        if 盒['完了']:
            丢掉(开始结果['value']['state'])
            return
        登录票=开始结果['value']
        盒['票']=登录票
        try:
            写地址(弹窗,登录票['authorizeUrl'])
        except Exception:
            丢掉(登录票['state'])
            关闭()
            结束('failed',登录被拦())
            return
        报告('waiting')
        到期=登录票.get('expiresAt')
        截止=float('nan') if 到期 is None else 解析时刻(到期)

        def 收到(事件:object):
            '码对上才兑换'
            登录码=读所有者登录码(事件,{
                'origin':登录票['messageOrigin'],'source':弹窗,'state':登录票['state'],
            })
            if 登录码 is None:
                return
            盒['等']=False
            停止函数=盒['停']
            盒['停']=None
            if callable(停止函数):
                停止函数()
            try:
                弹窗.postMessage({'type':所有者登录确认类型,'state':登录码['state']},登录票['messageOrigin'])
            except Exception:#应答送不出去也不挡住兑换
                pass
            报告('verifying')

            def 跑兑换():
                '宿主读回 verified 才算这一页登录完成'
                兑换结果=获取方法(宿主,'redeem')(登录码['code'],登录码['state'])
                if 兑换结果.get('ok') is True and isinstance(兑换结果.get('value'),dict) and 兑换结果['value'].get('state')=='verified':
                    结束('verified')
                    return
                结束('failed',登录未完成() if 兑换结果.get('ok') is True else 兑换结果.get('reason'))

            兑线=threading.Thread(target=跑兑换)
            兑线.daemon=True
            兑线.start()

        页面.addEventListener('message',收到)
        盒['等']=True

        def 看():
            '到期或弹窗关掉都算这次失败'
            while 盒['等'] is True and 盒['完了'] is not True:
                time.sleep(0.5)
                if 截止==截止 and 现在()>=截止:
                    丢掉(登录票['state'])
                    结束('failed',登录已过期())
                    return

        看线=threading.Thread(target=看)
        看线.daemon=True
        看线.start()

        def 停止等():
            '卸下消息和轮询'
            盒['等']=False
            页面.removeEventListener('message',收到)

        盒['停']=停止等

    起线=threading.Thread(target=跑开始)
    起线.daemon=True
    起线.start()

    def 取消():
        '登录继续等。不再关掉弹窗，也不丢掉这张票'
        return

    return {'cancel':取消}
