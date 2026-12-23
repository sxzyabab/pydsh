'''桥接 HTTP 载体：路由和页面都在 pywebbridge 上，索引行留在本服务。不认识 harness，也不直接发文件。

本文件的英文名对应 Node HTTP 与 EventEmitter 接口，不可改：桥接响应与套接字壳上的
body status headers method url signal json setHeader getHeader writeHead end destroy
write on off once。网页服务器对外方法用中文。
'''
from __future__ import annotations
import errno,re
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ipaddress import ip_address as 地址解析,IPv4Address as 四版地址,IPv6Address as 六版地址
from os.path import abspath as 绝对路径
from ssl import SSLContext as 安全上下文类,PROTOCOL_TLS_SERVER as 服务端协议
from threading import Event as 事件门闩,Lock as 锁,Thread as 线程
from pywebbridge.桥接服务 import 桥接服务器
from pywebbridge.桥接协议 import 增强ws连接
from flask import Response as 瓶响应
from werkzeug.serving import make_server as 制作服务器
from ...依赖.cordis import 服务
from ...基础设施.通用工具 import 重载运算符
from .异常 import 网页服务器错误,拒绝非字面地址
from . import 异常
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '异常',
    '配置','网页服务器','桥接响应',
    '是通配主机','是回环主机','规范化绑定地址','绑定网址主机',
]

地址占用码=errno.EADDRINUSE

class 桥接响应:
    '获取路由返回的应答。正文可以事后再赋，流式正文用可迭代对象'
    def __init__(自身,正文:object=None,状态:int=200,头:dict|None=None):
        '记下状态、头和正文'
        自身.body=正文
        自身.status=状态
        自身.headers={} if 头 is None else dict(头)

def _转瓶响应(结果:object)->object:
    '把桥接应答或状态字典交给 Flask'
    if isinstance(结果,桥接响应):
        正文=结果.body
        状态=结果.status
        头=结果.headers
    elif isinstance(结果,dict) and 'status' in 结果:
        正文=结果.get('body')
        状态=结果.get('status',200)
        头=结果.get('headers') or {}
    else:
        return 结果
    if isinstance(正文,str):
        正文=正文.encode('utf-8')
    return 瓶响应(b'' if 正文 is None else 正文,status=状态,headers=头)

class 请求适配:
    'Flask 请求上供获取处理函数用的几个字段'
    def __init__(自身,瓶请求:object):
        '从当前请求抄方法、网址和头'
        自身.method=瓶请求.method
        自身.url=瓶请求.url
        自身.headers={头名.lower():头值 for 头名,头值 in 瓶请求.headers.items()}
        自身._瓶=瓶请求
        自身.signal=None
    def json(自身)->object:
        '解析 JSON 正文。坏了就是 None'
        return 自身._瓶.get_json(silent=True)

class 响应收集:
    'writeHead/end 处理函数写到这里，再交给 Flask'
    def __init__(自身):
        '空应答'
        自身.status=200
        自身.headers={ }
        自身.headersSent=False
        自身._段=[]
    def setHeader(自身,名:str,值:object):
        '记一个头'
        自身.headers[名]=值
    def getHeader(自身,名:str)->object:
        '读一个头'
        return 自身.headers.get(名)
    def writeHead(自身,状态:int,头:dict|None=None):
        '记下状态和可选头'
        自身.status=状态
        if isinstance(头,dict):
            自身.headers.update(头)
        自身.headersSent=True
    def end(自身,数据:object=None):
        '收下最后一块正文'
        if isinstance(数据,str):
            数据=数据.encode('utf-8')
        if 数据 is not None:
            自身._段.append(数据)
        自身.headersSent=True
    def destroy(自身):
        '丢掉正文'
        自身._段=[]

def 地址种类(主机:object)->int:
    '4、6 或 0。区号只出现在 IPv6 上'
    if not isinstance(主机,str) or 主机=='':
        return 0
    裸=主机
    #区号必须非空、不含 %，而且主机里要有冒号
    if '%' in 主机:
        裸,区号=主机.split('%',1)
        if 区号=='' or '%' in 区号 or ':' not in 裸:
            return 0
    try:
        地址=地址解析(裸)
    except ValueError:
        return 0
    if isinstance(地址,四版地址):
        return 4
    return 6

def 解析地址字面量(主机:object)->四版地址|六版地址|None:
    '具体 IP。点分尾巴按地址自己的低 32 位，IPv4 映射收成 IPv4。区号先拿掉'
    if 地址种类(主机)==0:
        return None
    区号位置=主机.find('%')
    裸=主机 if 区号位置<0 else 主机[:区号位置]
    #点分尾巴改成两段十六进制，避免被当成 IPv4 映射地址
    匹配=re.match(r'^(.*:)(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$',裸)
    if 匹配 is not None:
        高=(int(匹配.group(2))<<8)|int(匹配.group(3))
        低=(int(匹配.group(4))<<8)|int(匹配.group(5))
        裸=匹配.group(1)+format(高,'x')+':'+format(低,'x')
    try:
        地址=地址解析(裸)
    except ValueError:
        return None
    if isinstance(地址,六版地址) and 地址.ipv4_mapped is not None:
        return 地址.ipv4_mapped
    return 地址

def 是通配地址(地址:四版地址|六版地址)->bool:
    '只有全零地址才算通配，0/8 里的其它地址不是'
    return bool(地址.is_unspecified)

def 是通配主机(主机:object)->bool:
    'IPv4 全零、IPv6 全零，以及 IPv4 全零的映射写法'
    地址=解析地址字面量(主机)
    if 地址 is None:
        return False
    return 是通配地址(地址)

def 是回环主机(主机:object)->bool:
    '127/8、::1，以及它们的映射写法和区号写法'
    地址=解析地址字面量(主机)
    if 地址 is None:
        return False
    return bool(地址.is_loopback)

def 规范化绑定地址(主机:object)->str:
    'IPv4 和映射地址写成点分四段，其余写成压缩 IPv6。区号不出现'
    地址=解析地址字面量(主机)
    if 地址 is None:
        拒绝非字面地址(主机)
    return str(地址)

def 绑定网址主机(主机:str)->str|None:
    '回环用规范文本。其它地址保留原文。IPv6 加方括号。非回环区号写不进网址'
    区号位置=主机.find('%')
    裸=主机 if 区号位置<0 else 主机[:区号位置]
    #非回环地址的区号无法写进网址
    if (not 是回环主机(裸)) and 区号位置>=0:
        return None
    if 是回环主机(裸):
        文本=规范化绑定地址(裸)
    else:
        文本=主机
    if 地址种类(文本)==6:
        return '['+文本+']'
    return 文本

def 读取传输材料(字段:str,路径:str)->str:
    '读一份 PEM。读不到或空文件都失败，避免听上一个完不成握手的端口'
    try:
        with open(路径,'r',encoding='utf-8') as 文件:
            内容=文件.read()
    except OSError:
        raise 网页服务器错误(f'网页服务器读不到 TLS 材料：{字段}')
    if 内容.strip()=='':
        raise 网页服务器错误(f'网页服务器的 TLS 材料是空的：{字段}')
    return 内容

@数据类(frozen=True)
class 传输安全材料:
    '证书与私钥的文件路径'
    证书文件:str
    密钥文件:str


@数据类(frozen=True)
class 网页服务器配置:
    '校验后的监听地址、端口、TLS 与中间件'
    主机:str
    端口:int
    传输安全:传输安全材料|None=None
    中间件:object=None


@数据类(frozen=True)
class 网页路由:
    '一条已解析的路由。登记入口收字典，进服务后只留这个对象'
    种类:str
    路径:str
    获取:object=None
    处理:object=None
    方法:tuple=('GET','POST','HEAD')

    @classmethod
    def 从原始(类,数据:object)->网页路由:
        '路由字典只在登记入口出现。没有 kind 且带 handler 的是升级'
        if type(数据) is not dict:
            raise 网页服务器错误('网页服务器：路由必须是对象')
        if 'path' not in 数据 or not isinstance(数据['path'],str) or 数据['path']=='':
            raise 网页服务器错误('网页服务器：路由必须有路径')
        获取=数据['fetch'] if 'fetch' in 数据 else None
        处理=数据['handler'] if 'handler' in 数据 else None
        if 'kind' in 数据:
            种类=数据['kind']
        elif 处理 is not None and 获取 is None:
            种类='upgrade'
        else:
            种类='exact'
        if 'methods' in 数据 and 数据['methods'] is not None:
            方法=tuple(数据['methods'])
        elif 获取 is not None:
            方法=('GET',)
        else:
            方法=('GET','POST','HEAD')
        return 类(种类,数据['path'],获取,处理,方法)


class 配置模式:
    '监听地址、端口和 TLS。通配地址在这里拒绝'
    def 校验数据(自身,数据:dict|None=None)->网页服务器配置:
        '主机必须是具体 IP 字面量。显式 tls 空值保持空值'
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise 网页服务器错误('网页服务器：配置必须是对象')
        if 'host' not in 数据:
            raise 网页服务器错误('网页服务器：必须给主机地址')
        主机=数据['host']
        地址=解析地址字面量(主机) if isinstance(主机,str) else None
        if 地址 is None:
            拒绝非字面地址(主机)
        if 是通配地址(地址):
            raise 网页服务器错误(f'网页服务器：主机 {主机!r} 是未指定地址，不能绑所有网卡')
        if 'port' not in 数据:
            raise 网页服务器错误('网页服务器：必须给端口')
        端口=数据['port']
        if isinstance(端口,bool) or not isinstance(端口,int) or 端口<0 or 端口>65535:
            raise 网页服务器错误('网页服务器：端口必须是 0 到 65535 的整数')
        传输安全=None
        if 'tls' in 数据:
            原始安全=数据['tls']
            #显式 null 保持空，不当成缺省对象
            if 原始安全 is not None:
                if not isinstance(原始安全,dict):
                    raise 网页服务器错误('网页服务器：tls 必须是对象')
                if 'certFile' not in 原始安全 or not isinstance(原始安全['certFile'],str):
                    raise 网页服务器错误('网页服务器：缺少 tls.certFile')
                if 'keyFile' not in 原始安全 or not isinstance(原始安全['keyFile'],str):
                    raise 网页服务器错误('网页服务器：缺少 tls.keyFile')
                传输安全=传输安全材料(原始安全['certFile'],原始安全['keyFile'])
        #装配方包在桥外面的一层 WSGI 中间件工厂
        中间件=数据['中间件'] if '中间件' in 数据 else None
        if 中间件 is not None:
            if callable(中间件) is False:
                raise 网页服务器错误('网页服务器：中间件 必须是可调用对象')
        return 网页服务器配置(主机,端口,传输安全,中间件)

    @重载运算符('()')
    def 解析配置(自身,数据:dict|None=None)->网页服务器配置:
        '直接调用时同样解析'
        return 自身.校验数据(数据)

配置=配置模式()


class 事件表:
    'on / once / off'
    def __init__(自身):
        '按事件名存放'
        自身.表={}

    def on(自身,事件:str,监听:可调用):
        '把监听器登记到这个事件名下'
        自身.表.setdefault(事件,[]).append(监听)

    def off(自身,事件:str,监听:可调用):
        '从事件名下摘掉这个监听器。没有登记过就不动'
        列表=自身.表.get(事件)
        if 列表 is not None and 监听 in 列表:
            列表.remove(监听)

    def once(自身,事件:str,监听:可调用):
        '跑完就摘'
        def 一次(*参数:object):
            '摘掉后再调用'
            自身.off(事件,一次)
            监听(*参数)
        自身.on(事件,一次)

    def 发出(自身,事件:str,*参数:object):
        '拷贝后再调，监听器可以改表'
        for 监听 in list(自身.表.get(事件,())):
            监听(*参数)


class 套接字壳:
    '加强封装后的 ws 连接上的 write / destroy / on / once。原始就是那条封装对象'
    def __init__(自身,连接:object,头:dict|None=None):
        '记下连接。头由升级登记从这次请求抄来'
        自身.原始=连接
        自身.destroyed=False
        自身.事件=事件表()
        自身.headers={} if 头 is None else 头

    def write(自身,数据:object):
        '字符串按 utf-8 交给连接的 send'
        if isinstance(数据,str):
            数据=数据.encode('utf-8')
        elif not isinstance(数据,bytes):
            数据=bytes(数据)
        自身.原始.发送(数据)#连接自己组帧

    def destroy(自身,错误:object=None):
        '关掉连接并发出 close。带错误时先发出 error。close 失败也照样把异常抛出去'
        if 自身.destroyed:
            return
        自身.destroyed=True
        if 错误 is not None:
            自身.事件.发出('error',错误)
        try:
            自身.原始.关闭()
        finally:#关闭抛了，监听方仍然要收到 close
            自身.事件.发出('close')

    def on(自身,事件:str,监听:可调用):
        '把监听器登记到这条连接的事件名下'
        自身.事件.on(事件,监听)

    def off(自身,事件:str,监听:可调用):
        '从这条连接上摘掉这个监听器'
        自身.事件.off(事件,监听)

    def once(自身,事件:str,监听:可调用):
        '只跑一次'
        自身.事件.once(事件,监听)


class 升级请求适配:
    '升级处理函数用的方法、网址、头和正文读口'
    def __init__(自身,方法:str,网址:str,头:dict,读口:object):
        '从这次握手抄来'
        自身.method=方法
        自身.url=网址#含查询串
        自身.headers=头
        自身.rfile=读口


class 网页服务器(服务):
    '启动即监听。同一种类加路径不能重复。回退席只能有一个主人'
    依赖=[]
    Config=配置
    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '只记下配置。读证书和 bind 在初始化'
        super().__init__(上下文,'webServer')
        配置值=配置.校验数据(配置值)
        自身.配置主机=配置值.主机
        自身.配置端口=配置值.端口
        自身.传输安全=配置值.传输安全
        自身.精确={}
        自身.前缀={}
        自身.升级={}
        自身.回退=None
        自身.监听端口=None
        自身.锁=锁()#只护路由表
        自身.桥接=None#pywebbridge 应用，初始化时才有
        自身.服务器=None#werkzeug 服务器，初始化时才有
        自身.线程=None
        自身.安全上下文=None#初始化时才装证书
        自身.活壳=set()#还活着的升级连接。拆除时逐个销毁，等待它们的视图结束
        自身.中间件=配置值.中间件
        自身.__dict__[服务.初始化]=自身._初始化#纤程读实例字典，依赖就绪后监听

    @property
    def 端口(自身)->int|None:
        '配置端口为 0 时这里是系统分配的值。还没 bind 则是空'
        return 自身.监听端口

    @property
    def 主机(自身)->str:
        '配置里的绑定地址，区号也留着'
        return 自身.配置主机

    @property
    def 协议(自身)->str:
        '配置了 TLS 就是 https:。看配置，不看某条请求的头'
        if 自身.传输安全 is None:
            return 'http:'
        return 'https:'

    def 获取源(自身)->str:
        '本机客户端访问这个监听器的根网址'
        主机=绑定网址主机(自身.配置主机)
        if 主机 is None:
            raise 网页服务器错误(f'网页服务器：绑定地址 {自身.配置主机!r} 带有接口区域，写不进网址')
        if 自身.监听端口 is None:
            raise 网页服务器错误('网页服务器：监听器尚未绑定端口')
        return 自身.协议+'//'+主机+':'+str(自身.监听端口)

    def 登记页面(自身,路径:str,处理函数:可调用):
        '把一条 pywebbridge 页面路由挂上。页面路由与桥同寿命，没有拆除器'
        应用=自身.桥接
        if 应用 is None:
            raise 网页服务器错误('网页服务器：页面路由必须在监听建立之后登记')
        应用.桥接页面路由(路径)(处理函数)

    def 开始接受(自身):
        '全部路由登记完之后再开线程接请求。重复调用是空操作'
        if 自身.服务器 is None:
            raise 网页服务器错误('网页服务器：必须先完成监听初始化再开始接受请求')
        if 自身.线程 is not None:
            return
        服务线程=线程(target=自身.服务器.serve_forever,daemon=True)#阻塞到拆除时的 shutdown
        服务线程.start()
        自身.线程=服务线程

    def 登记路由(自身,原始:object)->可调用:
        '重复的种类加路径直接抛。拆除时只删这一次登记的那条'
        路由=网页路由.从原始(原始)
        表=自身.精确 if 路由.种类=='exact' else 自身.前缀
        with 自身.锁:
            if 路由.路径 in 表:
                raise 网页服务器错误(f'网页服务器：{路由.种类} 路由 {路由.路径!r} 已经登记')
            表[路由.路径]=路由
        自身._挂桥接(路由)#桥已经在听就立刻挂上
        def 拆除():
            '删掉这条路由。失败向上抛'
            with 自身.锁:
                if 路由.路径 in 表 and 表[路由.路径] is 路由:
                    del 表[路由.路径]
        return 拆除

    def 登记获取(自身,原始:dict)->可调用:
        '把原来挂在连接上的获取处理改挂到这座桥'
        方法=['GET']
        if 'methods' in 原始 and 原始['methods'] is not None:
            方法=原始['methods']
        return 自身.登记路由({
            'kind':'exact',
            'path':原始['path'],
            'fetch':原始['fetch'],
            'methods':方法,
        })

    def _包上中间件(自身,应用:object)->object:
        '没给就原样返回。只包 WSGI，页面套接字仍走 flask_sock'
        if 自身.中间件 is None:
            return 应用
        return 自身.中间件(应用)

    def _挂桥接(自身,路由:网页路由):
        '精确路径和前缀路径挂到 Flask。没有种类的升级路径挂到桥的套接字'
        应用=自身.桥接
        #桥还没建时先返回，_初始化 会再挂已登记的路由
        if 应用 is None:
            return
        路径=路由.路径
        if 路由.种类=='upgrade':
            #处理函数若留下连接，视图要等到壳的 close，否则 flask_sock 收掉它
            def 入口(连接:object,路由:网页路由=路由):
                '把连接包成套接字壳，再交给登记的处理函数。视图留到壳拆掉'
                from flask import request as 瓶请求
                头={头名.lower():头值 for 头名,头值 in 瓶请求.headers.items()}
                壳=套接字壳(增强ws连接(连接),头)
                自身.活壳.add(壳)
                请求=升级请求适配(瓶请求.method,瓶请求.url,头,壳.原始.套接字.makefile('rb'))
                结束=事件门闩()
                def 停():
                    '拆掉后放开这条视图'
                    自身.活壳.discard(壳)
                    结束.set()
                壳.once('close',停)
                try:
                    路由.处理(请求,壳,b'')
                except Exception as 错误:
                    自身.记录(错误)
                    if not 壳.destroyed:
                        壳.destroy()
                if not 壳.destroyed:
                    结束.wait()
            应用.套接字.route(路径,endpoint=路径)(入口)
            return
        def 视图(路由:网页路由=路由)->object:
            '把这次 HTTP 交给路由上的处理函数'
            from flask import request as 瓶请求
            请求=请求适配(瓶请求)
            if 路由.获取 is not None:
                return _转瓶响应(路由.获取(请求))
            写出=响应收集()
            路由.处理(请求,写出)
            正文=b''.join(写出._段)
            return 瓶响应(正文,status=写出.status,headers=写出.headers)
        方法=list(路由.方法)
        应用.add_url_rule(路径,endpoint=路径,view_func=视图,methods=方法)
        if 路由.种类=='prefix':
            应用.add_url_rule(路径+'/<path:其余>',endpoint=路径+'/其余',view_func=视图,methods=方法)

    def 登记升级(自身,原始:object)->可调用:
        '同一路径只能有一个协议主人。拆除时只删这一次登记'
        路由=网页路由.从原始(原始)
        with 自身.锁:
            if 路由.路径 in 自身.升级:
                raise 网页服务器错误(f'网页服务器：升级路由 {路由.路径!r} 已经登记')
            自身.升级[路由.路径]=路由
        自身._挂桥接(路由)#桥已经在听就立刻挂上
        def 拆除():
            '删掉这条升级。失败向上抛'
            with 自身.锁:
                if 路由.路径 in 自身.升级 and 自身.升级[路由.路径] is 路由:
                    del 自身.升级[路由.路径]
        return 拆除

    def 登记回退(自身,处理:object)->可调用:
        '第二个登记直接抛'
        with 自身.锁:
            if 自身.回退 is not None:
                raise 网页服务器错误('网页服务器：回退已经有主人')
            自身.回退=处理
        def 拆除():
            '清空回退'
            with 自身.锁:
                if 自身.回退 is 处理:#后来换过主人就不动
                    自身.回退=None
        return 拆除

    def 收集索引注入(自身)->list:
        '每次调用都新发一次 webserver/index-inject'
        表=[]
        自身.所属上下文.广播('webserver/index-inject',表)#听众按激活顺序往表里追加
        return 表

    def 记录(自身,错误:object):
        '记警告，不退出进程'
        if not isinstance(错误,Exception):
            错误=网页服务器错误(str(错误))
        自身.所属上下文.日志.警告(错误)

    def _初始化(自身):
        '读 TLS，然后 bind。失败则这条纤程失败'
        安全上下文=None
        if 自身.传输安全 is not None:
            证书路径=绝对路径(自身.传输安全.证书文件)
            密钥路径=绝对路径(自身.传输安全.密钥文件)
            读取传输材料('certFile',证书路径)
            读取传输材料('keyFile',密钥路径)
            安全上下文=安全上下文类(服务端协议)
            try:
                安全上下文.load_cert_chain(certfile=证书路径,keyfile=密钥路径)
            except Exception:
                raise 网页服务器错误('网页服务器的证书和私钥无法配对')
        自身.安全上下文=安全上下文#连接线程用它握手
        try:
            自身.桥接=桥接服务器()#页面和路由同一座桥
            #初始化前登记的，这时才挂上
            for 已有 in list(自身.精确.values())+list(自身.前缀.values()):
                自身._挂桥接(已有)
            for 已有升级 in list(自身.升级.values()):
                自身._挂桥接(已有升级)
            #bind 在调用线程同步完成，端口冲突当场抛出，端口 0 也能拿回系统给的真值。
            #先不 serve_forever：Flask 首个请求之后拒绝再登记路由，所以必须等整棵树挂完再开始接
            应用=自身._包上中间件(自身.桥接)
            服务器=制作服务器(自身.配置主机,自身.配置端口,应用,threaded=True,ssl_context=安全上下文)
            自身.服务器=服务器
            自身.监听端口=服务器.server_port
        except OSError as 错误:
            码=getattr(错误,'winerror',None)#Windows 用 winerror
            if 码 is None:
                码=getattr(错误,'errno',None)
            if 码 in (地址占用码,10048):#10048 是 WSAEADDRINUSE
                raise 网页服务器错误(f'网页服务器：地址已被占用 {自身.配置主机}:{自身.配置端口}') from 错误
            raise
        def 关闭():
            '停服务线程并销毁还活着的升级连接。拆除路径不得抛异常'
            for 壳 in list(自身.活壳):#停回调会改集合，先复制
                try:
                    壳.destroy()
                except Exception as 错误:#单条失败不能抛，否则纤程树拆不掉
                    自身.记录(错误)
            自身.活壳.clear()
            if 自身.服务器 is not None:#监听还没起就不用停
                if 自身.线程 is not None:#没在 serve_forever 时 shutdown 会一直等
                    try:
                        自身.服务器.shutdown()
                    except Exception as 错误:
                        自身.记录(错误)#端口随后由 server_close 放掉
                自身.服务器.server_close()
                自身.服务器=None
        yield 关闭#纤程交出的拆除器

default=网页服务器#Cordis 类插件
