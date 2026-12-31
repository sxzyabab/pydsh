'远程连接：二维码、私密链接与配对登录的所有者授权'
#单树里没有 connection 对端认证；浏览器页面由 pywebbridge 在同一进程绘制
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import ipaddress
lazy from threading import Lock as 锁
lazy from urllib.parse import urlsplit,parse_qs
lazy from pydantic import BaseModel,ConfigDict,Field,model_validator
lazy from ...依赖.cordis import 服务
lazy from ...宿主.web服务器 import 桥接响应
lazy from pywebbridge.桥接服务 import 获取请求信息
lazy from . import 服务端
lazy from .异常 import 远程连接错误
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from .服务端 import (
    类型,
    编解码,
    登录票据,
    远程认证,
    宿主路由,
    登录页,
    配对申请,
    配对路由,
)
lazy from .服务端.登录票据 import 登录票据仓
lazy from .服务端.远程认证 import 远程浏览器认证
lazy from .服务端.宿主路由 import 处理登录,是二维码登录
lazy from .服务端.登录页 import 渲染登录页,画不可用页
lazy from .服务端.配对申请 import 配对申请仓
lazy from .服务端.配对路由 import 登记配对路由
lazy from . import (
    远程连接控制器,
    登录链接控制器,
    配对审批,
    远程连接分区,
    远程连接设置,
    配对申请界面,
    登录链接吐司,
    样式_远程连接分区,
    样式_配对申请,
)

lazy from .远程连接控制器 import 远程连接控制器 as 控制器类
lazy from .远程连接控制器 import 变化事件
lazy from .登录链接控制器 import 登录链接控制器 as 链接类
lazy from .配对审批 import 配对审批 as 审批类
lazy from .远程连接设置 import 远程连接设置
lazy from .远程连接分区 import 远程连接分区
lazy from .登录链接吐司 import 登录链接吐司
lazy from .配对申请界面 import 配对申请列表,配对吐司
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '异常','类型','编解码','登录票据','远程认证','宿主路由','登录页',
    '配对申请','配对路由','登记界面',
    '配置','远程连接配置','配对配置','远程连接','远程连接入口插件',
    '远程连接控制器','登录链接控制器','配对审批','远程连接分区','远程连接设置',
    '配对申请界面','登录链接吐司','样式_远程连接分区','样式_配对申请',
]

class 配对配置(BaseModel):
    '配对申请的数量、寿命与重试。缺席的键取默认值'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    请求寿命毫秒:int=Field(300000,alias='requestTtlMs',ge=1,le=定时器延迟上限毫秒,description='一条配对申请的存活时长')
    最大请求数:int=Field(32,alias='maxRequests',ge=1,description='同时挂着的配对申请上限')
    请求间隔毫秒:int=Field(1000,alias='requestIntervalMs',ge=1,le=定时器延迟上限毫秒,description='两次申请之间至少隔多久')
    轮询间隔毫秒:int=Field(2000,alias='pollIntervalMs',ge=1,le=定时器延迟上限毫秒,description='页面查配对结果的最小间隔')
    请求超时毫秒:int=Field(10000,alias='requestTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次配对请求的墙钟上限')
    最大重试:int=Field(3,alias='maxRetries',ge=0,description='失败后的重试次数')
    重试上限毫秒:int=Field(10000,alias='retryMaxDelayMs',ge=1,le=定时器延迟上限毫秒,description='重试退避的间隔上限')

    @model_validator(mode='after')
    def 核对时序(自身)->配对配置:
        '寿命要盖过轮询间隔，退避上限不能比轮询间隔还短'
        if 自身.请求寿命毫秒<=自身.轮询间隔毫秒:
            raise ValueError('pairing.requestTtlMs 必须大于 pairing.pollIntervalMs')
        if 自身.重试上限毫秒<自身.轮询间隔毫秒:
            raise ValueError('pairing.retryMaxDelayMs 不得小于 pairing.pollIntervalMs')
        return 自身


class 远程连接配置(BaseModel):
    '部署时限与配对参数。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    Cookie寿命天数:int=Field(30,alias='cookieMaxAgeDays',ge=1,description='登录 Cookie 的存活天数')
    票据寿命毫秒:int=Field(120000,alias='ticketLifetimeMs',ge=1,le=定时器延迟上限毫秒,description='一次登录票据的存活时长')
    轮询间隔毫秒:int=Field(1000,alias='pollIntervalMs',ge=100,le=定时器延迟上限毫秒,description='页面查登录结果的最小间隔')
    配对:配对配置=Field(default_factory=配对配置,description='配对申请的参数')


class 远程连接(服务):
    '所有者授权的浏览器登录：二维码、私密链接或配对申请'
    #credentials 不放进注入：本清单未必挂凭据提供方，放入会让纤程一直等待；初始化时缺则明确抛错
    依赖=['webServer','webApp']
    Config=远程连接配置

    def __init__(自身,上下文:上下文,配置值:远程连接配置):
        '建票仓、配对仓与页面会话表'
        super().__init__(上下文,'remoteConnection')
        自身.配置=配置值
        自身.票仓=登录票据仓()
        自身.配对=配对申请仓(配置值.配对)
        自身.拥有者=上下文
        自身.已拆除=False
        自身.认证=None
        自身.页面会话=set()
        自身.页面会话锁=锁()
        自身.__dict__[服务.初始化]=自身._初始化

    def _初始化(自身):
        '准备凭据，登记登录页、兑换与配对路由。缺 credentials 时明确报错'
        上下文=自身.拥有者
        凭据=上下文.get('credentials')#宽松读取：未挂提供方时为 None，不放进 依赖 以免纤程挂起
        if 凭据 is None:
            raise 远程连接错误(
                '远程连接需要 credentials 服务以持久化浏览器会话签名密钥；'
                '当前树未挂凭据提供方，请先装配后再启用 remote-connection。'
            )
        自身.认证=远程浏览器认证.创建(凭据,自身.配置.Cookie寿命天数)
        if 自身.已停:
            return
        def 寿命():
            '登记页面与路由；拆除时停票、清空配对、拆路由'
            安全=上下文.webServer.协议=='https:'
            def 签发(请求:object)->str|None:
                '给当前请求签远程 Cookie'
                return 自身.认证.创建会话Cookie(请求,安全)
            def 已停()->bool:
                return 自身.已停
            def 消费令牌(令牌:str)->bool:
                '拆除之后不再消费凭据'
                return (not 自身.已停) and 自身.票仓.消费(令牌)
            def 登录兑换(请求:object)->桥接响应:
                'POST /?login=qr。不登记 GET /，避免抢 pywebbridge 网页壳'
                if 请求.method!='POST' or not 是二维码登录(请求.url) or 自身.已停:
                    return 桥接响应(None,404,{'cache-control':'no-store'})
                return 处理登录({
                    'root':上下文.webApp.getAdvertisedUrl(),
                    'available':自身.部署()['availability']=='available',
                    'consume':消费令牌,
                    'issueCookie':签发,
                    '已停':自身.已停,
                },请求)
            #POST / 仅兑换；登录页由 接管页面 在网页壳首页内画，不再单独登记桥页面
            拆兑换=上下文.webServer.登记路由({
                'kind':'exact',
                'path':'/',
                'fetch':登录兑换,
                'methods':['POST'],
            })
            拆配对=登记配对路由(上下文,自身.配对,已停,签发)
            def 拆除():
                '停票、清空配对、停页面会话、拆兑换与配对路由'
                自身.已拆除=True
                with 自身.页面会话锁:
                    会话们=list(自身.页面会话)
                for 会话 in 会话们:
                    会话.停止()
                自身.票仓.拆除()
                自身.配对.清空()
                拆配对()
                拆兑换()
            yield 拆除
        上下文.副作用(寿命,'remote-connection: routes')

    @property
    def 已停(自身)->bool:
        '插件拆除或纤程卸载'
        if 自身.已拆除:
            return True
        纤程=getattr(自身.拥有者,'fiber',None) or getattr(自身.拥有者,'纤程',None)
        if 纤程 is None:
            return False
        uid=getattr(纤程,'uid',True)
        return uid is None

    def 接管页面(自身,窗口:object)->bool:
        '本机回环地址直接放行；远程未认证或二维码登录时在本页画登录界面并接管这一页'
        if 自身.已停:
            画不可用页(窗口)
            return True
        if 自身.认证 is None:
            return False
        安全=自身.拥有者.webServer.协议=='https:'
        请求信息=获取请求信息(窗口)
        头表=请求信息.get('头') if isinstance(请求信息,dict) else None
        小写头={str(名).lower():值 for 名,值 in 头表.items()} if isinstance(头表,dict) else {}
        网址=请求信息.get('网址') if isinstance(请求信息,dict) else ''
        if 是二维码登录(网址):
            渲染登录页(窗口,自身,安全)
            return True
        主机=小写头.get('host')
        主机名=''
        if isinstance(主机,str):
            主机名=主机[1:主机.find(']')] if 主机.startswith('[') else 主机.split(':')[0]
        if 主机名 in ('localhost','::1') or 主机名.startswith('127.'):
            return False#本机即所有者，远程登录只管别的设备；本机也是配对批准的设备
        if 自身.认证.已认证({'headers':小写头},安全):
            return False
        渲染登录页(窗口,自身,安全)
        return True

    def status(自身,标识:str|None=None)->dict:
        '部署前提与一张邀请状态；不含凭据'
        自身.要求所有者()
        return {**自身.部署(),'ticket':自身.票仓.状态(标识),'pollIntervalMs':自身.配置.轮询间隔毫秒}

    def create(自身)->dict:
        '生成一次性登录邀请，替换旧票'
        自身.要求所有者()
        return 自身.票仓.创建(自身.登录根('qr'),自身.配置.票据寿命毫秒)

    def loginUrl(自身)->str:
        '带进程启动 Token 的公告链接'
        自身.要求所有者()
        网址=自身.令牌登录网址(自身.登录根('token'))
        if 网址 is None:
            raise 远程连接错误('remote-connection/token-unavailable：此 Host 未启用 Token 登录。')
        return 网址

    def cancel(自身,标识:str)->str:
        '取消未用邀请；已签发的浏览器会话不撤销'
        自身.要求所有者()
        自身.票仓.取消(标识)
        return 自身.票仓.状态(标识)

    def pairingRequests(自身)->dict:
        '待批列表。上游有 AbortSignal 参数，本迁移禁止取消信号，拆除后直接报错'
        自身.要求所有者()
        if 自身.已停:
            raise 远程连接错误('remote-connection/disposed：远程登录已不可用。')
        return {'requests':自身.配对.列表(),'pollIntervalMs':自身.配置.配对.轮询间隔毫秒}

    def decidePairing(自身,标识:str,决定:str)->str:
        '批准或拒绝。上游有 AbortSignal，本迁移用已停标志'
        自身.要求所有者()
        if 自身.已停:
            raise 远程连接错误('remote-connection/disposed：远程登录已不可用。')
        return 自身.配对.决定(标识,决定)

    def 要求所有者(自身):
        '单树里同进程即所有者，不再按 invocation/peer/principal 判定；拆除后仍拒绝'
        if 自身.已停:
            raise 远程连接错误('remote-connection/disposed：远程登录已不可用。')

    def 登录根(自身,方法:str)->str:
        '可用或 Token 且允许时返回公告根'
        部署=自身.部署()
        if 部署['availability']!='available' and (方法=='qr' or not 部署['loginUrlAllowed']):
            raise 远程连接错误(
                'remote-connection/unavailable：请先配置可到达且受信任的网址，再远程登录。'
                '原因：'+部署['availability']
            )
        return 部署['url']

    def 部署(自身)->dict:
        '公告网址可达性与信任'
        网址=自身.ctx.webApp.getAdvertisedUrl()
        根=urlsplit(网址)
        主机=根.hostname or ''
        if 主机.endswith('.localhost') or 主机 in ('[::]','0.0.0.0','::'):
            return {'url':网址,'availability':'unreachable-host','loginUrlAllowed':False}
        准入=自身.拥有者.bail(
            自身.拥有者.webServer,
            'webserver/authorize',
            {'headers':{'host':根.netloc,'origin':f'{根.scheme}://{根.netloc}'},'method':'GET','url':根.geturl(),'transport':'http'},
            'anonymous',
        ) if hasattr(自身.拥有者,'bail') else None
        允许登录=isinstance(准入,dict) and 准入.get('kind')=='allow'
        if 主机 in ('localhost','[::1]','::1') or (主机.startswith('127.') and _是ipv4(主机)):
            return {'url':网址,'availability':'unreachable-host','loginUrlAllowed':允许登录}
        return {'url':网址,'availability':'available' if 允许登录 else 'untrusted-host','loginUrlAllowed':允许登录}

    def 令牌登录网址(自身,基址:str)->str|None:
        '从 webserver/entry-url 找带单个 token 的同根条目'
        条目=[]
        自身.拥有者.广播('webserver/entry-url',基址,条目)
        根=urlsplit(基址)
        for 候选 in 条目:
            链接=候选.get('url') if isinstance(候选,dict) else getattr(候选,'url',None)
            if 链接 is None:
                continue
            拆=urlsplit(链接)
            查询=parse_qs(拆.query,keep_blank_values=True)
            令牌们=查询.get('token') or []
            if (
                拆.scheme==根.scheme and 拆.netloc==根.netloc and 拆.path==根.path
                and len(令牌们)==1 and 令牌们[0]
            ):
                return 链接
        return None

def _是ipv4(主机:str)->bool:
    try:
        return isinstance(ipaddress.ip_address(主机),ipaddress.IPv4Address)
    except ValueError:
        return False

def 登记界面(上下文:上下文,配置值:object=None):
    '在网页设置里登记分区。桌面壳跳过'
    def 有桌面()->bool:
        return False
    #页面到达后再判定桌面壳；无页面时按网页路径登记
    def 接线(子上下文:上下文):
        '等 remoteConnection 就绪'
        远程=子上下文.remoteConnection
        控制=控制器类(远程,子上下文)
        地址盒={'值':None}
        def 取地址()->object:
            部署=控制.读快照().部署
            return 部署.get('url') if isinstance(部署,dict) else None
        def 可复制()->bool:
            return 地址盒['值'] is not None
        链接=链接类(远程,取地址,可复制,子上下文)
        def 已确认(标识:object):
            '列表侧摘掉已决项；本迁移列表自轮询，空操作即可'
            return None
        审批=审批类(远程,已确认,子上下文)
        def 配对面(*位置参数:object)->dict:
            '审批控制器与决定动作'
            return {'审批控制器':审批}
        合并={
            '邀请控制器':控制,
            '链接控制器':链接,
            '审批控制器':审批,
            'remoteConnection':远程,
        }
        def 拆控制()->可调用:
            def 拆():
                控制.拆除()
            return 拆
        子上下文.副作用(拆控制,'remote-connection: invitation lifetime')
        def 拆链接()->可调用:
            def 拆():
                链接.拆除()
            return 拆
        子上下文.副作用(拆链接,'remote-connection: login link')
        def 跟部署()->可调用:
            def 听():
                部署=控制.读快照().部署
                地址=部署.get('url') if isinstance(部署,dict) and 部署.get('loginUrlAllowed') else None
                if 地址==地址盒['值']:
                    return
                地址盒['值']=地址
                链接.作废()
                if 地址 is not None:
                    链接.加载()
            return 子上下文.监听(变化事件,听)
        子上下文.副作用(跟部署,'remote-connection: login address')
        def 登记分区()->object:
            def 分区标签()->str:
                '设置分区的标题'
                return '远程连接'
            return 子上下文.slots.register({
                'name':'settings.section',
                'id':'remote-connection',
                'order':25,
                'label':分区标签,
                'children':{
                    'settings.remoteConnection.content':{'kind':'single','scope':'root','inject':合并},
                    'settings.remoteConnection.extensions':{'kind':'list','scope':'root','inject':合并},
                },
            },远程连接设置)
        子上下文.slots.inject('settings.section',登记分区)
        def 登记正文()->object:
            def 注入正文(*位置参数:object)->dict:
                '设置分区正文份额'
                return 合并
            return 子上下文.slots.register({
                'name':'settings.remoteConnection.content',
                'inject':注入正文,
            },远程连接分区)
        子上下文.slots.inject('settings.remoteConnection.content',登记正文)
        def 登记复制吐司()->object:
            def 注入吐司(*位置参数:object)->dict:
                '复制提示吐司份额'
                return {'链接控制器':链接}
            return 子上下文.slots.register({
                'name':'shell.overlay',
                'id':'remote-connection-copy',
                'inject':注入吐司,
            },登录链接吐司)
        子上下文.slots.inject('shell.overlay',登记复制吐司)
        def 激活审批与吐司():
            '激活审批，并登记配对吐司'
            审批.激活()
            def 拆审批():
                审批.拆除()
            def 登记配对吐司()->object:
                return 子上下文.slots.register({
                    'name':'shell.overlay',
                    'id':'remote-connection-pairing-notice',
                    'inject':配对面,
                },配对吐司)
            拆吐司=子上下文.slots.inject('shell.overlay',登记配对吐司)
            def 拆():
                拆吐司()
                拆审批()
            return 拆
        激活审批与吐司()
        控制.加载()
    上下文.inject(['remoteConnection'],接线)

class 远程连接入口插件:
    '构造宿主服务；有槽位后再挂设置界面（单树里宿主与界面同进程）'
    依赖=['webServer','webApp']
    Config=远程连接配置

    def __init__(自身,上下文:上下文,配置值:远程连接配置):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身)->object:
        '建远程连接服务；它的初始化是生成器，原样交回由框架收集拆除器'
        上下文=自身.上下文
        服务实例=远程连接(上下文,自身.配置值)

        def 挂界面(子上下文:上下文,*位置参数:object):
            'slots 就绪后登记设置分区'
            登记界面(子上下文)

        上下文.依赖启动(['slots'],挂界面)
        return 服务实例.初始化()

default=远程连接入口插件
