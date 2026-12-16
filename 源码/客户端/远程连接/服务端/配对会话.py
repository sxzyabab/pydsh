'登录页的配对流程：配对文案、状态机、网络与页面写回'
import json,math,re,secrets,ssl,time,uuid
from queue import Empty as 队列空,Queue as 队列
from threading import (
    Condition as 条件,
    Event as 门闩,
    Lock as 锁,
    Thread as 线程,
)
from urllib.request import Request as 网址请求,urlopen as 打开网址
from pywebbridge.元素 import text
from pywebbridge.异常 import 连接断开
from .编解码 import 编码base64url

__all__=['配对会话']

################################  配对文案  ################################

配对码模式=re.compile(r'[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{8}')

配对匿名={
    'pairTitle':'配对此设备',
    'pairHint':'申请后，在另一台已登录设备的“设置 → 远程连接”核对配对码并批准，此设备将自动登录。',
    'pairCreating':'正在申请配对…',
    'pairWaiting':'正在等待批准…',
    'pairCancelling':'正在取消申请…',
    'pairReplacing':'正在取消原申请，随后重新申请…',
    'pairChecking':'正在确认登录状态…',
    'pairRecovering':'正在自动重新连接…',
    'pairRateLimited':'请求过于频繁，稍后自动重试…',
    'pairRateLimitError':'请求过于频繁，请稍后重新申请',
    'pairCheckError':'无法确认登录状态，请检查网络后重新申请',
    'pairCode':'配对码',
    'pairRemaining':'剩余时间：{time}',
    'pairDenied':'申请已被拒绝，可以重新申请',
    'pairExpired':'申请已过期，请重新申请',
    'pairError':'无法完成配对，请检查网络后重新申请',
    'pairCreateError':'无法申请配对，请检查网络后重新申请',
    'pairCancel':'取消申请',
    'pairAgain':'重新申请',
}

配对按钮='申请配对'

配对状态文字={
    'creating':配对匿名['pairCreating'],
    'waiting':配对匿名['pairWaiting'],
    'cancelling':配对匿名['pairCancelling'],
    'replacing':配对匿名['pairReplacing'],
    'checking':配对匿名['pairChecking'],
    'denied':配对匿名['pairDenied'],
    'expired':配对匿名['pairExpired'],
    'cancelled':'',
    'error':配对匿名['pairError'],
}

################################  小工具  ################################

def 单调毫秒():
    '同一次进程内的单调时钟，倒计时用'
    return time.monotonic()*1000

################################  配对状态机  ################################

class 配对会话:
    '一张登录页的配对流程。网络在后台线程跑，状态只经这一页的窗口写回'
    def __init__(自身,窗口,配置,已停判定,日志,源,Cookie头):
        '按 id 取节点，随后由 开始 起线程。窗口是登录页自己的窗口，不是应用页的'
        自身.登录页窗口=窗口
        自身.配置=配置
        自身.已停判定=已停判定
        自身.日志=日志
        自身.源=源
        自身.Cookie头=Cookie头
        文档=窗口.document
        自身.申请钮=文档.按ID查询元素('auth-pair-request')
        自身.取消钮=文档.按ID查询元素('auth-pair-cancel')
        自身.面板=文档.按ID查询元素('auth-pair-panel')
        自身.消息=文档.按ID查询元素('auth-pair-message')
        自身.剩余=文档.按ID查询元素('auth-pair-countdown')
        自身.配对码=文档.按ID查询元素('auth-pair-code')
        自身.锁=锁()
        自身.唤醒=条件(自身.锁)
        自身.停门闩=门闩()
        自身.世代=0
        自身.待办=[]
        自身.凭据=None
        自身.票据=None
        自身.截止=0.0
        自身.操作='request'
        自身.忙=False
        自身.活着=True
        自身.线程=线程(target=自身.跑配对,daemon=True)
        自身.连接上下文=None
        if 源.startswith('https:'):
            #目标就是本进程这一个监听器，浏览器已接受过它的证书；urllib 不复用那份信任决定
            上下文对象=ssl.create_default_context()
            上下文对象.check_hostname=False
            上下文对象.verify_mode=ssl.CERT_NONE
            自身.连接上下文=上下文对象
        自身.申请钮.addEventListener('click',自身.收到申请)
        自身.取消钮.addEventListener('click',自身.收到取消)
        窗口.addEventListener('pagehide',自身.收到隐藏)
        窗口.addEventListener('pageshow',自身.收到显示)
        窗口.addEventListener('unload',自身.收到卸载)

    ################################  线程寿命  ################################

    def 开始(自身):
        '起配对线程'
        自身.线程.start()

    def 停止(自身):
        '置停止门闩并叫醒所有等待者'
        with 自身.锁:
            if 自身.停门闩.is_set():
                return
            自身.停门闩.set()
            自身.世代+=1
            自身.唤醒.notify_all()

    def 等待结束(自身):
        '等配对线程退出；超时要如实记录，不能当作已停止'
        超时=自身.配置['requestTimeoutMs']/1000+5
        自身.线程.join(超时)
        if 自身.线程.is_alive():
            自身.日志.警告('remote-connection: 配对线程在页面结束时仍未停止')

    def 跑配对(自身):
        '配对线程主体：取命令执行，页面隐藏时只做连通性探测'
        上次探测=0.0
        try:
            while not 自身.停门闩.is_set():
                if 自身.已停判定():
                    return
                with 自身.锁:
                    while not 自身.待办 and not 自身.停门闩.is_set():
                        自身.唤醒.wait(0.5)
                    if 自身.停门闩.is_set():
                        return
                    命令=自身.待办.pop(0)
                if 命令=='申请':
                    自身.申请()
                elif 命令=='取消':
                    自身.取消申请()
                elif 命令=='恢复':
                    自身.恢复()
                现在=单调毫秒()
                if (not 自身.活着) and 现在>=上次探测:
                    上次探测=现在+5000
                    #隐藏的页面不再发网络请求，但仍要认得出连接已经没了
                    自身.登录页窗口.document.visibilityState
        except 连接断开:
            自身.日志.警告('remote-connection: 登录页连接已断开，配对线程收尾')
        except Exception as 错误:
            自身.日志.错误('remote-connection: 配对线程异常停止',错误)
        finally:
            自身.停止()

    ################################  页面事件  ################################

    def 收到申请(自身,事件=None):
        '申请配对按钮'
        自身.下达('申请')

    def 收到取消(自身,事件=None):
        '取消申请按钮'
        自身.下达('取消')

    def 收到隐藏(自身,事件=None):
        '页面隐藏：暂停轮询，保留凭据与票据'
        with 自身.锁:
            if not 自身.活着:
                return
            自身.活着=False
            自身.世代+=1
            自身.忙=False
            自身.唤醒.notify_all()

    def 收到显示(自身,事件=None):
        '页面从隐藏恢复'
        with 自身.锁:
            if 自身.活着 or 自身.停门闩.is_set():
                return
            自身.活着=True
        if 自身.凭据 is not None:
            自身.下达('恢复')

    def 收到卸载(自身,事件=None):
        '页面卸载就是这条桥连接的结束'
        自身.停止()

    ################################  世代与等待  ################################

    def 下达(自身,命令):
        '把命令交给配对线程，同时作废在途的旧流程'
        with 自身.锁:
            if 自身.停门闩.is_set():
                return
            自身.世代+=1
            自身.忙=False
            自身.待办.append(命令)
            自身.唤醒.notify_all()

    def 重置(自身):
        '作废在途流程并清忙标志，返回新世代'
        with 自身.锁:
            自身.世代+=1
            自身.忙=False
            自身.唤醒.notify_all()
            return 自身.世代

    def 仍然当前(自身,世代):
        '这个世代还是最新的，且没有停'
        with 自身.锁:
            return 自身.世代==世代 and not 自身.停门闩.is_set()

    def 等待(自身,毫秒,世代):
        '可被新命令或停止打断的等待'
        with 自身.锁:
            if 自身.世代!=世代 or 自身.停门闩.is_set():
                return False
            自身.唤醒.wait(毫秒/1000)
            return 自身.世代==世代 and not 自身.停门闩.is_set()

    ################################  流程  ################################

    def 申请(自身):
        '首次申请造凭据，已有凭据则替换'
        if not 自身.活着 or 自身.忙:
            return
        if 自身.凭据 is None:
            自身.凭据={
                'id':str(uuid.uuid4()),
                'secret':编码base64url(secrets.token_bytes(32)),
            }
            自身.截止=单调毫秒()+自身.配置['requestTtlMs']
            自身.执行('request')
            return
        自身.执行('replace')

    def 取消申请(自身):
        '只取消自己发起的申请'
        if 自身.活着 and 自身.凭据 is not None and ((not 自身.忙) or 自身.操作=='request'):
            自身.执行('cancel')

    def 恢复(自身):
        '页面回来后接着原流程'
        自身.执行('request' if 自身.票据 is None else 'status')

    def 执行(自身,下一操作):
        '同步跑完一次配对操作，每一步都按世代检查是否已被顶替'
        世代=自身.重置()
        自身.操作=下一操作
        过期=下一操作=='check' or 单调毫秒()>=自身.截止
        自身.忙=过期 or 下一操作!='status'
        if 过期:
            状态='checking'
        elif 下一操作=='request':
            状态='creating'
        elif 下一操作=='replace':
            状态='replacing'
        elif 下一操作=='cancel':
            状态='cancelling'
        else:
            状态='waiting'
        自身.显示(状态)
        if 过期:
            应答=自身.读取('check',状态,世代)
            if not 自身.仍然当前(世代):
                return
            if 应答 is not None and 应答['状态']==200:
                自身.跳转()
                return
            if 应答 is None or 应答['状态']!=401:
                自身.失败(配对匿名['pairCheckError'],应答)
                return
        if not 过期:
            自身.启动倒计时(世代)
        if 自身.票据 is None:
            应答=自身.读取('request',状态,世代)
            if not 自身.仍然当前(世代):
                return
            收到=自身.认票据(应答)
            if 收到 is None:
                自身.失败(配对匿名['pairCreateError'],应答)
                return
            自身.票据=收到
            自身.截止=min(自身.截止,单调毫秒()+收到['expiresInMs'])
            if not 过期:
                if 单调毫秒()>=自身.截止:
                    自身.执行('check' if 下一操作=='request' else 下一操作)
                    return
                自身.启动倒计时(世代)
        if 下一操作=='request' and not 过期:
            自身.忙=False
            自身.显示('waiting')
            if not 自身.等待(自身.票据['pollIntervalMs'],世代):
                return
            自身.执行('status')
            return
        应答=自身.读取('status' if 下一操作=='status' and not 过期 else 'cancel',状态,世代)
        if not 自身.仍然当前(世代):
            return
        if 应答 is not None and 应答['状态']==200:
            值=应答['值'] if isinstance(应答['值'],dict) else {}
            状态值=值.get('status')
            if 状态值=='completed':
                自身.跳转()
                return
            if 状态值=='expired' and not 过期:
                自身.截止=单调毫秒()
                自身.执行(下一操作 if 下一操作 in ('replace','cancel') else 'check')
                return
            if 状态值 in ('denied','cancelled','expired'):
                if 过期:
                    终态='cancelled' if 下一操作=='cancel' else 'expired'
                else:
                    终态=状态值
                自身.终止(终态)
                if 下一操作=='replace':
                    自身.申请()
                return
            if 下一操作=='status' and 状态值=='pending':
                自身.显示('waiting')
                if not 自身.等待(自身.票据['pollIntervalMs'],世代):
                    return
                自身.执行('status')
                return
        自身.失败(配对匿名['pairError'],应答)

    def 失败(自身,文本,应答):
        '写错误状态并停掉当前流程'
        自身.重置()
        错误文本=配对匿名['pairRateLimitError'] if 应答 is not None and 应答['状态']==429 else 文本
        自身.显示('error',错误文本)

    def 终止(自身,状态):
        '终态：丢掉凭据与票据'
        自身.重置()
        自身.凭据=None
        自身.票据=None
        自身.显示(状态)

    def 跳转(自身):
        '登录完成，回到应用根'
        自身.停止()
        自身.凭据=None
        自身.票据=None
        自身.登录页窗口.location.href='/'

    ################################  网络  ################################

    def 交换(自身,操作,世代):
        '一次配对请求。返回 {状态,值}，网络失败返回 None'
        if 操作=='check':
            方法='HEAD'
            地址=自身.源+'/'
            正文=None
            头={}
        else:
            方法='POST'
            地址=自身.源+'/pairing/'+操作
            正文=json.dumps(自身.凭据,separators=(',',':')).encode('utf-8')
            头={'content-type':'application/json'}
        if 自身.Cookie头 is not None:
            头['cookie']=自身.Cookie头
        请求=网址请求(地址,data=正文,method=方法,headers=头)
        结果=队列()

        def 跑请求():
            '一次 urllib 调用，结果放回队列'
            try:
                应答=打开网址(
                    请求,
                    timeout=自身.配置['requestTimeoutMs']/1000,
                    context=自身.连接上下文,
                )
            except Exception:
                结果.put(None)
                return
            try:
                状态=应答.status
                if 操作!='check' and 状态==200:
                    try:
                        值=json.loads(应答.read().decode('utf-8'))
                    except ValueError:
                        结果.put(None)
                        return
                    结果.put({'状态':状态,'值':值})
                    return
                应答.read()
                结果.put({'状态':状态,'值':None})
            finally:
                应答.close()

        线程(target=跑请求,daemon=True).start()
        期限=单调毫秒()+自身.配置['requestTimeoutMs']
        while 单调毫秒()<期限:
            if not 自身.仍然当前(世代):
                return None
            try:
                return 结果.get(timeout=0.1)
            except 队列空:
                continue
        return None

    def 读取(自身,操作,状态,世代,失败数=0):
        '按 429 与 5xx 重试，退避上限取配置'
        应答=自身.交换(操作,世代)
        if not 自身.仍然当前(世代):
            return None
        if 应答 is not None and 应答['状态']!=429 and 应答['状态']<500:
            return 应答
        if 失败数==自身.配置['maxRetries']:
            return 应答
        if 应答 is not None and 应答['状态']==429:
            自身.显示(状态,配对匿名['pairRateLimited'])
        else:
            自身.显示(状态,配对匿名['pairRecovering'])
        延迟=min(自身.配置['retryMaxDelayMs'],自身.配置['pollIntervalMs']*(2**失败数))
        if not 自身.等待(延迟,世代):
            return None
        return 自身.读取(操作,状态,世代,失败数+1)

    def 认票据(自身,应答):
        '把 200 回复收成票据；字段不合规就当没收到'
        if 应答 is None or 应答['状态']!=200 or not isinstance(应答['值'],dict):
            return None
        值=应答['值']
        凭据=自身.凭据
        if 值.get('id')!=凭据['id'] or 值.get('secret')!=凭据['secret']:
            return None
        码=值.get('code')
        if not isinstance(码,str) or 配对码模式.fullmatch(码) is None:
            return None
        权威=值.get('authority')
        if not isinstance(权威,str) or 权威=='':
            return None
        来源=值.get('sourceIp')
        if 来源 is not None and not isinstance(来源,str):
            return None
        过期=值.get('expiresInMs')
        if isinstance(过期,bool) or not isinstance(过期,int) or 过期<=0:
            return None
        间隔=值.get('pollIntervalMs')
        if isinstance(间隔,bool) or not isinstance(间隔,int) or 间隔<=0:
            return None
        return {
            'id':凭据['id'],
            'secret':凭据['secret'],
            'code':码,
            'authority':权威,
            'sourceIp':来源,
            'expiresInMs':过期,
            'pollIntervalMs':间隔,
        }

    ################################  页面写回  ################################

    def 显示(自身,状态,文本=None):
        '按状态写回面板、消息、配对码与两个按钮'
        自身.状态=状态
        已到期=自身.凭据 is not None and 单调毫秒()>=自身.截止
        自身.面板.hidden=状态=='cancelled'
        自身.面板.setAttribute('data-state',状态)
        自身.消息.替换全部子节点(text(配对状态文字.get(状态,'') if 文本 is None else 文本))
        自身.消息.setAttribute('role','alert' if 状态=='error' else 'status')
        自身.配对码.hidden=自身.票据 is None
        if 自身.票据 is None:
            自身.配对码.替换全部子节点()
        else:
            码=自身.票据['code']
            自身.配对码.替换全部子节点(text(码[:4]+' '+码[4:]))
        自身.剩余.hidden=自身.票据 is None or 已到期 or 状态=='error'
        自身.取消钮.hidden=自身.凭据 is None or 已到期 or 状态=='error' or 状态=='checking'
        自身.取消钮.disabled=自身.忙 and 状态!='creating'
        if 状态=='creating':
            自身.申请钮.替换全部子节点(text(配对匿名['pairCreating']))
        elif 状态=='cancelled':
            自身.申请钮.替换全部子节点(text(配对按钮))
        else:
            自身.申请钮.替换全部子节点(text(配对匿名['pairAgain']))
        自身.申请钮.disabled=自身.忙

    def 启动倒计时(自身,世代):
        '起一条倒计时线程，世代一变就自行退出'
        自身.倒计时=线程(target=自身.跑倒计时,args=(世代,),daemon=True)
        自身.倒计时.start()

    def 跑倒计时(自身,世代):
        '每秒更新剩余时间，到点触发下一步'
        try:
            while not 自身.停门闩.is_set():
                if not 自身.仍然当前(世代):
                    return
                剩余=自身.截止-单调毫秒()
                if 剩余<=0:
                    操作=自身.操作
                    if 操作 not in ('replace','cancel'):
                        操作='check'
                    自身.下达(操作)
                    return
                自身.写剩余(剩余)
                if not 自身.等待(min(1000,剩余),世代):
                    return
        except 连接断开:
            自身.日志.警告('remote-connection: 登录页连接已断开，倒计时线程收尾')
            自身.停止()
        except Exception as 错误:
            自身.日志.错误('remote-connection: 倒计时线程异常停止',错误)
            自身.停止()

    def 写剩余(自身,毫秒):
        '剩余时间写成 m:ss'
        秒=math.ceil(毫秒/1000)
        自身.剩余.替换全部子节点(text(配对匿名['pairRemaining'].replace(
            '{time}',
            f'{秒//60}:{秒%60:02d}',
        )))
