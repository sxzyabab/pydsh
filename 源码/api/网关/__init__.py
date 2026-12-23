'通过 Cordis 服务与已注册提供方做在线 Typert Remote 分发。wireStream、open、failure、request、service、peer、signal、uplink、uplinkWindow 对应上游 TypertGateway 协议接口，保留英文'
from __future__ import annotations
import inspect,math,re
from collections import deque
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类,replace as 替换
from threading import Condition as 条件变量,Event as 事件门闩,Thread as 线程
from typing import TYPE_CHECKING as 仅类型检查
from urllib.parse import urlsplit
from uuid import uuid4 as 生成标识
from ...依赖.cordis import 服务
from ...基础设施.通用工具 import 获取内部数据,紧凑json编码
from ...类型化远程调用.协议 import 取远程错误,远程json工具,远程标记工具,远程错误
from . import 异常,流协议,访问,网关
from .异常 import 网关错误
from .流协议 import (
    远程流复用路径,远程事件流端点,远程事件结果端点,远程事件流载荷,远程事件流就绪,
    流协议工具,进程内事件中心,
)
from .访问 import 访问资源工具
from ...api.远程访问 import 访问请求
from .网关 import 远程流复用服务器
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['网关服务','网关配置','配置']

默认收件箱字节=262144
源JSON编解码={'mode':'src-json'}
普通调用路径='/api'

@数据类(frozen=True)
class 网关配置:
    '网关传输配置。上行收件箱至少 1 字节'
    收件箱字节:int=默认收件箱字节

class 配置模式:
    '校验并规范化网关传输配置'
    def 校验数据(自身,数据:网关配置|dict|None=None)->网关配置:
        '缺席字段用默认值。校验通过后返回完整配置对象'
        if isinstance(数据,网关配置):
            return 数据
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise TypeError('网关配置必须是对象')
        收件箱=数据['streamInboxBytes'] if 'streamInboxBytes' in 数据 else 默认收件箱字节
        if type(收件箱) is bool or type(收件箱) is not int or 收件箱<1:
            raise ValueError('streamInboxBytes 必须是至少为 1 的整数')
        return 网关配置(收件箱)

配置=配置模式()#加载器读取的模式

@数据类(frozen=True)
class 调用请求:
    '一次 Remote 调用请求。参数是已解析的线协议参数字典'
    命名空间:str
    方法:str
    参数:dict
    对等:dict
    信号:object=None
    上行:object=None
    上行窗口:object=None

@数据类(frozen=True)
class 上行来源:
    '网关调用读取上行时的载体输入'
    源:object
    窗口:object
    编解码:dict
    端点:str

@数据类(frozen=True)
class 已准备调用:
    '已解析描述符、访问判定与参数后的待执行调用'
    端点:str
    描述符:dict
    接收方:object
    参数:tuple
    方法:object
    调用:object

class 网关对象工具:
    '判断对象形态和读取服务壳下原始实例'
    @staticmethod
    def 是对象(值:object)->bool:
        '对应 JS 的对象或函数。数字、字符串、布尔和 None 不是'
        if 值 is None or isinstance(值,(str,bytes,bool,int,float)):
            return False
        return True

    @staticmethod
    def 是普通对象(值:object)->bool:
        '数组不是普通对象。这里要求 dict'
        return type(值) is dict

    @staticmethod
    def 获取原始(接收方:object)->object:
        '壳下面的服务实例。没有壳则就是接收方'
        if not 网关对象工具.是对象(接收方):
            return 接收方
        目标=获取内部数据(接收方,'代理目标',None)
        if 网关对象工具.是对象(目标):
            return 目标
        return 接收方

class 网关对等工具:
    '对等端字典上的主体、交互方式与存活校验'
    @staticmethod
    def 主体(对等:dict)->dict:
        '对等端声明的主体'
        return 对等['principal']

    @staticmethod
    def 主体种类(对等:dict)->str:
        '主体种类 kind 字段'
        return 对等['principal']['kind']

    @staticmethod
    def 交互方式(对等:dict)->str:
        '对等端交互方式 interactions 字段'
        return 对等['interactions']

    @staticmethod
    def 是否所有者(对等:dict)->bool:
        '主体种类是否是所有者'
        return 网关对等工具.主体种类(对等)=='owner'

    @staticmethod
    def 断言存活(对等:dict|None,端点:str):
        '没有对等端则拒绝'
        if 对等 is None:
            raise 网关错误('gateway/peer-disposed',端点,'调用方 Peer 已被释放')

    @staticmethod
    def 要求交互(对等:dict,端点:str):
        '转发事件只接受 interactions=answer'
        if 网关对等工具.交互方式(对等)!='answer':
            raise 网关错误('gateway/interactions-forbidden',端点,'转发的 Remote 事件要求 interactions=answer')

class 网关错误工具:
    '把异常折成线协议失败信封'
    @staticmethod
    def 调用失败(错误:object)->dict:
        '把捕获错误折成调用失败信封'
        远程=取远程错误(错误)
        if 远程 is not None:
            return {'ok':False,'error':{'code':远程.code,'message':远程.message,'details':远程.details}}
        if isinstance(错误,BaseException):
            消息=getattr(错误,'message',None)#JS 的 Error.message
            if not isinstance(消息,str) or 消息=='':
                消息=str(错误)#对应 JS 的 String(error)
        else:
            消息=str(错误)
        return {'ok':False,'error':{'code':'gateway/internal','message':消息,'details':{}}}

    @staticmethod
    def 线路错误(错误:object)->dict:
        '流失败要的 code、message、details'
        return 网关错误工具.调用失败(错误)['error']

class 网关上行工具:
    '上行迭代源的释放与空源构造'
    @staticmethod
    def 释放上行(上行源:object):
        '没有人读的上行交还，让它别再缓冲。不额外等待'
        if 上行源 is None:
            return
        try:
            迭代=iter(上行源)
        except TypeError:
            return
        交还=getattr(迭代,'交还',None)
        if callable(交还):
            交还()
            return
        关闭=getattr(迭代,'close',None)
        if callable(关闭):
            关闭()

    @staticmethod
    def 空上行():
        '没有上行时立即结束'
        if False:#让它成为生成器
            yield None

class 网关请求工具:
    'Remote 请求的拼装、线值校验和绑定检查'
    @staticmethod
    def 拼端点(命名空间:str,方法:str)->str:
        '返回 namespace/method'
        return 命名空间+'/'+方法

    @staticmethod
    def 构造调用请求(端点:str,载荷:object,信号:object,对等:dict)->调用请求:
        '从 /api 载荷还原调用请求。已拆除的对等端直接拒绝'
        网关对等工具.断言存活(对等,端点)
        端点段=端点.split('/')
        if len(端点段)!=2 or 端点段[0]=='' or 端点段[1]=='':
            raise RuntimeError('非法的 Remote 端点 '+紧凑json编码(端点))
        if (type(载荷) is not dict
                or len(载荷)!=1
                or 'args' not in 载荷
                or type(载荷['args']) is not dict):
            raise RuntimeError('Remote 载荷必须恰好包含一个普通对象 args 字段')
        return 调用请求(端点段[0],端点段[1],载荷['args'],对等,信号)

    @staticmethod
    def 校验绑定(绑定记录:object,原始:object,服务键:str,端点:str,命名空间:str|None=None)->dict:
        '与接收方一致才通过'
        if (type(绑定记录) is not dict
                or 绑定记录.get('service') is not 原始
                or 绑定记录.get('serviceKey')!=服务键
                or not isinstance(绑定记录.get('namespace'),str)
                or (命名空间 is not None and 绑定记录.get('namespace')!=命名空间)):
            raise 网关错误(
                'gateway/binding-invalid',
                端点,
                '服务 '+紧凑json编码(服务键)+' 的 typertRemote 绑定不一致',
            )
        return 绑定记录

    @staticmethod
    def 校验签名(端点:str,方法:str):
        'SRC 参数必须是不重复的标识符，不能解构、默认或剩余'
        raise 网关错误(
            'gateway/signature-invalid',
            端点,
            'SRC 方法 '+紧凑json编码(方法)+' 必须使用不重复的标识符参数，不能解构、带默认值或剩余参数',
        )

    @staticmethod
    def 校验JSON值(json值:object,祖先:set):
        'null、字符串、布尔、有限数字、稠密数组、普通对象'
        if json值 is None or isinstance(json值,str) or isinstance(json值,bool):
            return
        if isinstance(json值,float):
            if math.isfinite(json值):
                return
            raise TypeError('非有限数字不能安全表示为 JSON')
        if isinstance(json值,int):#布尔已先返回，这里只剩整数
            return
        if not 网关对象工具.是对象(json值):
            raise TypeError(type(json值).__name__+' 不能安全表示为 JSON')
        身份=id(json值)
        if 身份 in 祖先:
            raise TypeError('循环值不能安全表示为 JSON')
        祖先.add(身份)
        try:
            if isinstance(json值,list):
                for 元素 in json值:#Python 列表没有 JS 数组的空洞
                    网关请求工具.校验JSON值(元素,祖先)
                return
            if type(json值) is not dict:
                raise TypeError('非普通对象不能安全表示为 JSON')
            for 键名,元素 in json值.items():
                if not isinstance(键名,str):#JS 的符号键在这里不会出现
                    raise TypeError('符号属性不能安全表示为 JSON')
                网关请求工具.校验JSON值(元素,祖先)
        finally:
            祖先.discard(身份)

    @staticmethod
    def 解码(编解码:object,线路值:object,端点:str,字段:str)->object:
        '严格模式先走 schema，再断言 JSON 安全'
        try:
            if isinstance(编解码,dict) and 编解码.get('mode')=='strict':
                线路值=编解码['create']().parse(线路值)
                if 线路值 is None:#可选编解码允许把值解成空
                    return 线路值
            网关请求工具.校验JSON值(线路值,set())
            return 线路值
        except 网关错误:#已经是网关错误就不再包一层
            raise
        except Exception as 原因:
            raise 网关错误(
                'gateway/input-invalid',
                端点,
                '线路字段 '+紧凑json编码(字段)+' 未通过边界校验',
                {'cause':原因,'field':字段},
            )

    @staticmethod
    def 断言事件名(事件对象:object):
        '事件名必须是非空字符串'
        if type(事件对象) is not dict or not isinstance(事件对象.get('event'),str) or 事件对象['event']=='':
            raise TypeError('网关：Remote 事件名必须是非空字符串')

class 上行解码器:
    'invocation.uplink() 返回的迭代。每项先过编解码，被拒绝则失败整条逻辑流'
    def __init__(自身,上行:object,编解码:dict,端点:str):
        '每项先过编解码'
        自身.编解码=编解码
        自身.端点=端点
        自身.已关=False
        自身.迭代=iter(上行)

    def __iter__(自身)->上行解码器:
        '自己就是迭代器'
        return 自身

    def __next__(自身)->object:
        '下一项。源结束则结束'
        if 自身.已关:
            raise StopIteration
        try:
            下一项=next(自身.迭代)
        except StopIteration:
            自身._收尾()
            raise
        if 下一项 is None and 自身.编解码.get('mode')=='src-json':#src-json 的缺席项就是 None
            解码值=None
        else:
            解码值=网关请求工具.解码(自身.编解码,下一项,自身.端点,'uplink')
        return 解码值

    def 交还(自身):
        '下行结束或方法不再读。未读项丢掉'
        if not 自身.已关:
            自身._收尾()
            关闭=getattr(自身.迭代,'交还',None)
            if not callable(关闭):
                关闭=getattr(自身.迭代,'close',None)
            if callable(关闭):
                关闭()

    def _收尾(自身):
        '标记关闭'
        自身.已关=True

class 网关调用:
    '方法通过上下文 invocation 读到的这一次调用。request、service、peer、signal 字段名保持协议原样'
    def __init__(自身,请求:dict,服务名:str,对等:dict,信号:object,上行:上行来源):
        '上行在第一次 uplink() 时才解码'
        自身.request=请求
        自身.service=服务名
        自身.peer=对等
        自身.signal=信号
        自身._上行=上行
        自身._解码器=None
        自身._已取=False

    @property
    def uplinkWindow(自身)->object:
        '载体给的帧容量。没有则 None'
        return 自身._上行.窗口

    def uplink(自身)->上行解码器:
        '每次调用只能取一次。没有声明上行时用 JSON 安全检查'
        if 自身._已取:
            raise RuntimeError('网关：'+自身._上行.端点+'：invocation.uplink() 每次调用只能使用一次')
        自身._已取=True
        自身._解码器=上行解码器(
            自身._上行.源,
            自身._上行.编解码,
            自身._上行.端点,
        )
        return 自身._解码器

    def 关闭(自身):
        '下行结束。没人取过的上行也交还，之后再 uplink() 会抛'
        if 自身._解码器 is not None:
            自身._解码器.交还()
            return
        自身._已取=True
        网关上行工具.释放上行(自身._上行.源)

class 远程事件队列:
    '一代客户端的拉取队列。中止时丢掉还没交出的帧'
    def __init__(自身):
        '空队列'
        自身.帧队列=deque()
        自身._条件=条件变量()
        自身.已关=False

    def 推入(自身,事件帧:dict):
        '入队。已关闭则丢'
        with 自身._条件:
            if 自身.已关:
                return
            自身.帧队列.append(事件帧)
            自身._条件.notify_all()

    def 结束(自身):
        '关闭。重复调用无效果'
        with 自身._条件:
            if 自身.已关:
                return
            自身.已关=True
            自身._条件.notify_all()

    def 迭代(自身):
        '拉到关闭'
        while True:
            with 自身._条件:
                if len(自身.帧队列)>0:
                    下一项=自身.帧队列.popleft()
                elif 自身.已关:
                    return
                else:
                    自身._条件.wait()
                    continue
            yield 下一项

class 远程事件客户端:
    '一代事件流客户端及其瀑布投递表'
    def __init__(自身,对等:dict,标识:str):
        '记下对等端、标识和空的投递表'
        自身.对等=对等
        自身.标识=标识
        自身.队列=远程事件队列()
        自身.投递={}
        自身.主体=网关对等工具.主体(对等)
        自身.回答=网关对等工具.是否所有者(对等)

class 挂起远程事件:
    '一次尚未结算的转发瀑布'
    def __init__(自身,标识:str,源:dict):
        '记下事件标识与事件源监听'
        自身.标识=标识
        自身.源=源
        自身.完成=事件门闩()
        自身.帧=None
        自身.投递=[]
        自身.放上下文=None

    def 包含客户(自身,客户:远程事件客户端)->bool:
        '按身份判断代际是否还在投递里'
        for 投递项 in 自身.投递:
            if 投递项 is 客户:
                return True
        return False

    def 移除客户(自身,客户:远程事件客户端):
        '按身份从投递列表摘掉'
        for 下标,投递项 in enumerate(自身.投递):
            if 投递项 is 客户:
                自身.投递.pop(下标)
                return

class 远程事件登记:
    '应用选定的转发事件源登记'
    def __init__(自身,宿主:dict):
        '记下宿主事实和完成门闩'
        自身.完成=事件门闩()
        自身.宿主=宿主

class 普通调用工具:
    '共享 /api 通道的一元调用：端点抽取、信封校验与响应编码'
    端点段模式=re.compile(r'^[A-Za-z0-9_$.-]+\Z',re.ASCII)

    @staticmethod
    def 端点(网址:str)->str|None:
        '从网址取出 /api 下的合法端点。不合法或不在通道下返回 None'
        路径=urlsplit(网址).path
        前缀=普通调用路径+'/'
        if not 路径.startswith(前缀):
            return None
        端点=路径[len(前缀):]
        for 段 in 端点.split('/'):
            if 段 in ('','.','..') or 普通调用工具.端点段模式.match(段) is None:
                return None
        return 端点

    @staticmethod
    def 文本响应(状态:int,文本:str)->dict:
        '纯文本响应'
        return {
            'status':状态,
            'headers':{'content-type':'text/plain; charset=utf-8'},
            'body':文本.encode('utf-8'),
        }

    @staticmethod
    def json响应(载荷:object)->dict:
        'JSON 响应'
        return {
            'status':200,
            'headers':{'content-type':'application/json'},
            'body':紧凑json编码(载荷).encode('utf-8'),
        }

    @staticmethod
    def 校验信封(正文:object)->tuple:
        '校验 client-request 信封。返回 (信封, 问题列表)；问题非空时信封为 None'
        问题=[]
        if type(正文) is not dict:
            return None, [{'message':'请求信封必须是对象'}]
        if 正文.get('type')!='client-request':
            问题.append({'field':'type','message':'type 必须是 client-request'})
        if not isinstance(正文.get('rpcId'),str):
            问题.append({'field':'rpcId','message':'rpcId 必须是字符串'})
        if not isinstance(正文.get('method'),str):
            问题.append({'field':'method','message':'method 必须是字符串'})
        if len(问题)>0:
            return None, 问题
        return {
            'rpcId':正文['rpcId'],
            'method':正文['method'],
            'payload':正文.get('payload'),
        }, []

    @staticmethod
    def 提取rpcId(正文:object)->str:
        '无效信封也尽量带回相关性标识'
        if type(正文) is dict and isinstance(正文.get('rpcId'),str):
            return 正文['rpcId']
        return 'invalid-request'

    @staticmethod
    def 失败信封(rpcId:str,错误码:str,消息:str,细节:dict)->dict:
        '一元失败响应信封'
        return {
            'type':'server-response',
            'rpcId':rpcId,
            'result':{'ok':False,'error':{'code':错误码,'message':消息,'details':细节}},
        }

    @staticmethod
    def 多部分响应(信封:dict,附件:list)->dict:
        '成功结果带字节附件时按 multipart/form-data 分段'
        边界='pydsh-gateway-'+生成标识().hex
        分段=[]
        表项=[]
        for 下标,附件项 in enumerate(附件):
            段名=f'bytes-{下标}'
            表项.append({'path':list(附件项['path']),'codec':'bytes','part':段名})
            分段.append(
                f'--{边界}\r\nContent-Disposition: form-data; name="{段名}"\r\n\r\n'.encode('utf-8')
            )
            分段.append(bytes(附件项['bytes']))
            分段.append(b'\r\n')
        元数据=dict(信封)
        元数据['attachments']=表项
        分段.append(
            f'--{边界}\r\nContent-Disposition: form-data; name="metadata"\r\n\r\n'.encode('utf-8')
        )
        分段.append(紧凑json编码(元数据).encode('utf-8'))
        分段.append(f'\r\n--{边界}--\r\n'.encode('utf-8'))
        return {
            'status':200,
            'headers':{'content-type':f'multipart/form-data; boundary={边界}'},
            'body':b''.join(分段),
        }

class 线路流门面:
    '上游 TypertGatewayWireStream 接口：open 与 failure 属性名对应协议公开接口'
    def __init__(自身,服务实例:网关服务):
        '记下提供线路流载体的网关服务'
        自身._服务=服务实例

    def open(自身,端点:str,载荷:object,上行:object,对等:dict,信号:object)->object:
        '打开一条逻辑流'
        return 自身._服务.打开线路流(端点,载荷,上行,对等,信号)

    def failure(自身,错误:object)->dict:
        '把流失败折成线路错误字段'
        return 网关错误工具.线路错误(错误)

class 网关服务(服务):
    '用严格生成定义或保守 SRC 标记，对照当前服务与 Typert 提供方做解析'
    依赖=['typert','remoteAccess']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '向活动的 Typert 注册表登记网关。配置先按模式归一化'
        super().__init__(上下文,'typertGateway')
        自身.传输配置=配置.校验数据({} if 配置值 is None else 配置值)
        自身.wireStream=线路流门面(自身)
        自身.源声明=None
        自身.远程事件=None
        自身.远程事件客户端={ }
        自身.待决远程事件={ }

        #服务表变化后丢掉 SRC 缓存，下次认领再扫
        def 清声明(_派发对象:object,_服务名:object,_实现:object):
            '服务表变化后重扫 SRC'
            自身.源声明=None
        上下文.监听('internal/service',清声明)

        #升级路由和就绪门都在网页回调里
        def 挂网页(网页上下文:上下文):
            '应用就绪之后才接受复用升级'
            def 开始听():
                '登记升级路由'
                def 打开复用(端点:str,载荷:object,上行:object,对等:dict,窗口:object)->object:
                    '复用服务器的打开函数已经带上对等端和上行窗口'
                    return 自身.打开线路流(端点,载荷,上行,对等,None,窗口)
                复用=远程流复用服务器(
                    打开复用,
                    自身.wireStream.failure,
                    自身.传输配置.收件箱字节,
                )
                def 登记普通调用()->可调用:
                    '挂上 /api 共享通道的一元调用路由'
                    return 网页上下文.webServer.登记路由({
                        'kind':'prefix',
                        'path':普通调用路径,
                        'methods':['POST'],
                        'requestBody':'buffered',
                        'fetch':自身.处理普通调用,
                    })
                网页上下文.副作用(登记普通调用,'api-gateway: '+普通调用路径+' 一元调用')
                def 效应():
                    '拆除时关掉复用'
                    def 拆除():
                        '关闭全部套接字'
                        复用.关闭()
                    yield 拆除
                    def 处理(请求:object,套接字:object,请求头:object):
                        '本进程页面就是所有者，不再向连接服务要准入'
                        对等={'principal':{'kind':'owner'},'interactions':'answer','ctx':网页上下文}
                        def 摘错误监听():
                            '摘掉错误监听。套接字可能不支持摘监听'
                            摘监听=getattr(套接字,'off',None)
                            if callable(摘监听):
                                摘监听('error',当错误)
                        def 当错误(错误:object=None):
                            '出错时摘掉错误监听'
                            del 错误#套接字事件可能传入错误对象
                            摘错误监听()
                        def 当关闭():
                            '关闭时摘掉错误监听'
                            摘错误监听()
                        if hasattr(套接字,'on'):
                            套接字.on('error',当错误)
                        if hasattr(套接字,'once'):
                            套接字.once('close',当关闭)
                        if getattr(套接字,'destroyed',False):
                            当关闭()
                            return
                        try:
                            复用.处理升级(请求,套接字,请求头,对等)
                        except Exception as 错误:
                            网页上下文.日志.错误(f'网关：Remote 流升级失败：{错误}')
                            if hasattr(套接字,'destroy'):
                                套接字.destroy()
                    路由={'path':远程流复用路径,'handler':处理}
                    yield 网页上下文.webServer.登记升级(路由)
                网页上下文.副作用(效应,'api-gateway: '+远程流复用路径+' WebSocket')

            #没有 appReady 就马上听，否则等到就绪回调
            就绪=网页上下文.反射.获取服务('appReady')
            if 就绪 is None:
                开始听()
            else:
                def 等就绪()->可调用:
                    '就绪前不接受流'
                    已关=False#拆除之后，迟到的就绪也不再听
                    def 到了():
                        '就绪回调'
                        nonlocal 已关
                        if not 已关:
                            开始听()
                    取消=就绪.onReady(到了)
                    def 拆除():
                        '取消尚未发生的就绪回调'
                        nonlocal 已关
                        已关=True
                        取消()
                    return 拆除
                网页上下文.副作用(等就绪,'api-gateway: application readiness')
        上下文.依赖启动(['webServer'],挂网页)#页面走桥接，不再等连接服务

    def 处理普通调用(自身,请求:object)->dict:
        '共享 /api 通道的一元调用：POST /api/<namespace>/<method>'
        端点=普通调用工具.端点(请求.url)
        if 请求.method!='POST' or 端点 is None:
            return 普通调用工具.文本响应(404,'未找到')
        if not 自身.认领端点(端点):
            return 普通调用工具.文本响应(404,'未找到')
        内容类型=请求.headers.get('content-type') or ''
        媒体类型=内容类型.split(';',1)[0].strip().lower()
        if 媒体类型!='application/json':
            return 普通调用工具.文本响应(415,'内容类型必须是 application/json')
        正文=请求.json()
        if 正文 is None:
            return 普通调用工具.文本响应(400,'请求正文不是 JSON')
        信封,问题=普通调用工具.校验信封(正文)
        if 信封 is None:
            错误信封=普通调用工具.失败信封(
                普通调用工具.提取rpcId(正文),'gateway/bad-request','无效的 client-request 消息',{'issues':问题},
            )
            return 普通调用工具.json响应(错误信封)
        if 信封['method']!=端点:
            错误信封=普通调用工具.失败信封(
                信封['rpcId'],'gateway/bad-request',
                f'method {紧凑json编码(信封["method"])} 与端点 {紧凑json编码(端点)} 不一致',
                {'issues':[]},
            )
            return 普通调用工具.json响应(错误信封)
        对等={'principal':{'kind':'owner'},'interactions':'answer'}
        try:
            结果=自身.分发调用(端点,信封['payload'],None,对等)
        except Exception as 错误:
            return 普通调用工具.文本响应(500,'处理失败：'+str(错误))
        附件=None
        if isinstance(结果,dict) and 'attachments' in 结果:
            附件=结果.pop('attachments')
        信封体={'type':'server-response','rpcId':信封['rpcId'],'result':结果}
        if 附件 is not None and len(附件)>0:
            return 普通调用工具.多部分响应(信封体,附件)
        return 普通调用工具.json响应(信封体)

    def 有活动客户端(自身)->bool:
        '是否有尚未取消、并且能回答瀑布的所有者事件流'
        for 客户 in 自身.远程事件客户端.values():
            if 客户.回答:
                return True
        return False

    def 登记远程事件(自身,事件源:可调用,宿主:dict)->可调用:
        '登记本应用选定的转发事件源。返回拆除器'
        if 自身.远程事件 is not None:
            raise RuntimeError('网关：转发的 Remote 事件源已经注册')
        事件流=事件源()
        登记=远程事件登记({'home':宿主['home']})
        def 消费():
            '消费。源自己结束时等挂起的瀑布自己收场'
            try:
                自身.消费远程事件(事件流,登记)
            except Exception:#源失败只收掉当前登记，不用它拒绝瀑布
                if 自身.远程事件 is not 登记:
                    return
                自身.关闭远程事件()
                if 自身.远程事件 is 登记:
                    自身.远程事件=None
            finally:
                登记.完成.set()
        线程(target=消费,daemon=True).start()#源消费不堵登记线程
        自身.远程事件=登记
        def 拆除():
            '等挂起的瀑布自己结束。不关闭正在读的事件源'
            自身.关闭远程事件()
        return 拆除

    def 认领端点(自身,端点:str)->bool:
        '两端非空。严格定义、曾见或 SRC 声明命中则认领'
        if 端点==远程事件结果端点:
            return True
        端点段=端点.split('/')
        if len(端点段)!=2 or 端点段[0]=='' or 端点段[1]=='':
            return False
        if 自身.ctx.typert.本地.取(端点) is not None or 自身.ctx.typert.本地.曾见(端点):
            return True
        if 自身.源声明 is None:
            自身.源声明=自身.收集源声明()
        return 端点 in 自身.源声明

    def 收集源声明(自身)->set:
        '遍历服务上的 typertRemote 绑定'
        认领=set()
        for 服务键,定义 in 自身.ctx.反射.属性表.items():
            if 定义.get('类型')!='服务':
                continue
            接收方=网关对象工具.获取原始(自身.ctx.反射.获取服务(服务键))
            if not 网关对象工具.是对象(接收方):
                continue
            绑定=getattr(接收方,'typertRemote',None)
            if type(绑定) is not dict or not isinstance(绑定.get('namespace'),str):
                continue
            命名空间=绑定['namespace']
            for 标记 in 远程标记工具.列出(接收方):
                认领.add(网关请求工具.拼端点(命名空间,标记['exportName'] if 'exportName' in 标记 else 标记['method']))
        return 认领

    def 直接执行(自身,端点:str,载荷:object,信号:object)->object:
        '本进程调用宿主方法，返回它交出的对象。不编码，不套流载体'
        对等={'principal':{'kind':'owner'},'interactions':'answer'}
        请求=网关请求工具.构造调用请求(端点,载荷,信号,对等)
        准备=自身.准备调用(请求)
        是流=准备.描述符.get('mode')=='stream'
        调用标记=准备.描述符.get('invocation')
        if isinstance(调用标记,dict) and 调用标记.get('mode')=='stream':#流标记也可能写在 invocation 上
            是流=True
        if 是流:
            return 准备.方法(*准备.参数)
        try:
            return 准备.方法(*准备.参数)
        finally:
            准备.调用.关闭()

    def 调用(自身,请求:调用请求)->object:
        '调用一个在线 Remote 方法，不假设载体信封'
        return 自身.调用已准备(自身.准备调用(请求))

    def 调用已准备(自身,准备:已准备调用)->object:
        '一元调用。流方法必须走流载体'
        if 准备.描述符.get('mode') is not None:
            raise 网关错误(
                'gateway/signature-invalid',
                准备.端点,
                '流式 Remote 方法必须通过流载体打开',
            )
        try:
            return 准备.方法(*准备.参数)
        finally:#一元调用的上行只在方法运行时可读
            准备.调用.关闭()

    def 打开流(自身,请求:调用请求)->object:
        '打开一条流方法，返回可取消的迭代'
        return 自身.打开业务流(请求)

    def 打开业务流(自身,请求:调用请求)->object:
        '流方法返回迭代。一元方法不能从这里打开'
        准备=自身.准备调用(请求)
        if 准备.描述符.get('mode') is None:
            准备.调用.关闭()
            raise 网关错误(
                'gateway/signature-invalid',
                准备.端点,
                '一元 Remote 方法不能通过流载体打开',
            )
        try:
            业务迭代=准备.方法(*准备.参数)
        except Exception:#方法抛了也要交还上行
            准备.调用.关闭()
            raise
        可迭代=网关对象工具.是对象(业务迭代) and (hasattr(业务迭代,'__iter__') or hasattr(业务迭代,'__next__'))
        if not 可迭代:
            准备.调用.关闭()
            raise 网关错误(
                'gateway/result-invalid',
                准备.端点,
                '流式 Remote 方法没有返回 Iterable 或 AsyncIterable',
                {'field':'result'},
            )
        return 自身.消费流(业务迭代,准备.调用)

    def 消费流(自身,业务迭代:object,调用:网关调用):
        '消费业务迭代。结束时先关上行再交还迭代器'
        迭代=iter(业务迭代)
        try:
            while True:
                try:
                    业务项=next(迭代)
                except StopIteration:
                    return
                yield 业务项
        finally:
            调用.关闭()
            交还=getattr(迭代,'close',None)
            if callable(交还):
                交还()

    def 分发调用(自身,端点:str,载荷:object,信号:object,对等:dict)->dict:
        '事件结果走专门路径，其余进入一元调用'
        if 端点==远程事件结果端点:
            try:
                网关对等工具.断言存活(对等,端点)
                网关对等工具.要求交互(对等,端点)
                if not 网关对等工具.是否所有者(对等):
                    raise 网关错误('gateway/invocation-unavailable',端点,'只有所有者 Peer 应答转发的 Remote 事件')
                if (type(载荷) is not dict or len(载荷)!=1 or 'args' not in 载荷):
                    raise RuntimeError('网关：Remote 事件结果必须恰好包含一个普通对象 args 字段')
                结果=流协议工具.解析远程事件结果(载荷['args'])
                客户=自身.远程事件客户端.get(结果['clientId'])
                if 客户 is None:
                    raise RuntimeError('网关：Remote 事件结果没有对应活动的事件流')
                if 客户.对等 is not 对等:
                    raise 网关错误('gateway/interactions-forbidden',端点,'Remote 事件结果属于另一个 Peer')
                自身.收取远程事件结果(客户,结果)
                return {'ok':True}
            except Exception as 错误:
                return 网关错误工具.调用失败(错误)
        return 自身.调用一元(端点,载荷,信号,对等)

    def 打开线路流(自身,端点:str,载荷:object,上行:object,对等:dict,信号:object,上行窗口:object=None)->object:
        'WebSocket 和进程内载体共用。事件流不读上行'
        if 端点==远程事件流端点:
            网关上行工具.释放上行(上行)#马上交还，避免进有界收件箱
            网关对等工具.断言存活(对等,端点)
            网关对等工具.要求交互(对等,端点)
            return 自身.打开远程事件(载荷,信号,对等)
        请求=网关请求工具.构造调用请求(端点,载荷,信号,对等)
        请求=替换(请求,上行=上行,上行窗口=上行窗口)
        return 自身.打开业务流(请求)

    def 打开远程事件(自身,载荷:object,信号:object,对等:dict):
        '打开一条转发事件流。载荷必须是 {args:{}}'
        参数=载荷.get('args') if type(载荷) is dict else None
        if (type(载荷) is not dict
                or len(载荷)!=1
                or 'args' not in 载荷
                or type(参数) is not dict
                or len(参数)!=0):
            raise 网关错误(
                'gateway/arguments-invalid',
                远程事件流端点,
                '转发的 Remote 事件流要求空的 args 对象',
            )
        登记=自身.远程事件
        if 登记 is None:
            raise 网关错误(
                'gateway/service-unavailable',
                远程事件流端点,
                '转发的 Remote 事件源不可用',
            )

        #按代际撞车就重抽。所有者补上还没结束的瀑布
        客户标识=str(生成标识())
        while 客户标识 in 自身.远程事件客户端:
            客户标识=str(生成标识())
        客户=远程事件客户端(对等,客户标识)
        自身.远程事件客户端[客户标识]=客户
        if 客户.回答:
            for 挂起 in 自身.待决远程事件.values():
                自身.投递远程事件(挂起,客户)

        #先交就绪帧，再拉队列。代际结束时摘掉客户端
        try:
            就绪=dict(远程事件流就绪)
            就绪['clientId']=客户标识
            就绪['host']=登记.宿主
            yield 就绪
            yield from 客户.队列.迭代()
        finally:
            自身.移除远程事件客户端(客户)

    def 消费远程事件(自身,事件源:object,登记:远程事件登记):
        '消费应用事件源。意外结束则抛'
        for 分发 in 事件源:
            if isinstance(分发,dict) and 'context' in 分发:
                自身.启动远程事件(分发)
            else:
                自身.广播远程事件(分发)
        raise RuntimeError('网关：转发的 Remote 事件源意外结束')

    def 广播远程事件(自身,事件帧:dict):
        '向所有代际推 emit。非所有者由资源判定整条收或整条不收'
        网关请求工具.断言事件名(事件帧)
        if not isinstance(事件帧.get('args'),list) or not 远程json工具.是否远程json值(事件帧['args']):
            raise TypeError('网关：Remote 事件 '+紧凑json编码(事件帧.get('event'))+' 的参数不是无损 JSON 数据')
        线路={'type':'emit','event':事件帧['event'],'args':事件帧['args']}
        进程内事件中心.投递(事件帧['event'],事件帧['args'])#本进程客户端不走套接字
        已解析=False#同一条事件的资源只算一次
        资源=None
        for 客户 in 自身.远程事件客户端.values():
            if not 客户.回答:
                if not 已解析:
                    资源=访问资源工具.事件资源(事件帧.get('resources'),事件帧['args'])
                    已解析=True
                if 资源 is None:#资源无效则这一条谁也不给
                    continue
                判定=自身.ctx.remoteAccess.判定访问(访问请求.从原始({
                    'principal':客户.主体,
                    'action':'event:'+事件帧['event'],
                    'resources':资源,
                }))
                if 判定.种类=='deny':
                    continue
            客户.队列.推入(线路)

    def 启动远程事件(自身,瀑布源:dict):
        '把一次瀑布投递给现有的所有者代际'
        挂起=None
        try:
            网关请求工具.断言事件名(瀑布源)
            if not 流协议工具.是否远程事件智能体标识(瀑布源['context']['agentId']):
                raise TypeError('网关：有作用域的 Remote 事件需要非空的 Agent 身份')
            投影=流协议工具.投影远程事件请求(瀑布源['request'],瀑布源['context']['subject'])#去掉 agent 和 signal
            标识=str(生成标识())
            while 标识 in 自身.待决远程事件:
                标识=str(生成标识())

            #先占住挂起对象，上下文拆除时要引用这一份
            挂起=挂起远程事件(标识,瀑布源)
            try:#上下文已经释放则交给宿主下一段
                def 效应(挂起:挂起远程事件=挂起)->可调用:
                    '上下文释放时等瀑布自己结束'
                    def 拆除():
                        'Agent Context 没了'
                        自身.取消远程事件(挂起)
                    return 拆除
                拆除上下文=瀑布源['context']['value'].副作用(
                    效应,
                    'api-gateway: Remote event '+紧凑json编码(瀑布源['event']),
                )
            except Exception:
                瀑布源['resolve']({'kind':'next'})
                return
            线路帧={
                'type':'waterfall',
                'event':瀑布源['event'],
                'eventId':标识,
                'agentId':瀑布源['context']['agentId'],
                'request':投影['request'],
            }
            挂起.帧=线路帧
            挂起.放上下文=拆除上下文
            自身.待决远程事件[标识]=挂起
            for 客户 in 自身.远程事件客户端.values():
                if 客户.回答:
                    自身.投递远程事件(挂起,客户)
        except Exception as 错误:
            #还没进入待决表时，才把这次失败交回事件源
            if 挂起 is None or 自身.待决远程事件.get(挂起.标识) is not 挂起:
                瀑布源['reject'](错误)

    def 投递远程事件(自身,挂起:挂起远程事件,客户:远程事件客户端):
        '把瀑布帧推给一代'
        if not 挂起.包含客户(客户):
            挂起.投递.append(客户)
        客户.投递[挂起.标识]=挂起
        客户.队列.推入(挂起.帧)

    def 收取远程事件结果(自身,客户:远程事件客户端,结果:dict):
        '结算一次客户端瀑布结果。过期结果无效果'
        挂起=自身.待决远程事件.get(结果['eventId'])
        if 挂起 is None or not 挂起.包含客户(客户):
            return
        自身.移除远程事件投递(挂起,客户)
        结局=结果['outcome']
        if 结局['kind']=='result':
            结算={'kind':'result'}
            if 'value' in 结局:
                结算['value']=结局['value']
            自身.结算远程事件(挂起,结算)
        elif 结局['kind']=='rejected':
            if 自身.待决远程事件.get(结果['eventId']) is 挂起:
                自身.结束远程事件(挂起)
                挂起.源['reject'](流协议工具.还原远程事件拒绝(结局['error']))#客户端的拒绝交回事件源
        elif len(挂起.投递)==0:#没有代际接住就交给宿主下一段
            自身.结算远程事件(挂起,{'kind':'next'})

    def 移除远程事件投递(自身,挂起:挂起远程事件,客户:远程事件客户端):
        '摘掉一代对某瀑布的投递'
        挂起.移除客户(客户)
        客户.投递.pop(挂起.标识,None)

    def 移除远程事件客户端(自身,客户:远程事件客户端):
        '代际结束'
        自身.远程事件客户端.pop(客户.标识,None)
        for 挂起 in list(客户.投递.values()):#摘的时候会改这张表
            自身.移除远程事件投递(挂起,客户)
        客户.队列.结束()

    def 结算远程事件(自身,挂起:挂起远程事件,结局:dict):
        '兑现源监听'
        自身.结束远程事件(挂起)
        挂起.源['resolve'](结局)

    def 取消远程事件(自身,挂起:挂起远程事件):
        '不拒绝还在挂起的瀑布，等它自己结束'
        if 自身.待决远程事件.get(挂起.标识) is not 挂起:
            return
        挂起.完成.wait()

    def 结束远程事件(自身,挂起:挂起远程事件):
        '摘掉挂起。不向代际推取消'
        自身.待决远程事件.pop(挂起.标识,None)
        try:
            if 挂起.放上下文 is not None:
                挂起.放上下文()
            for 客户 in list(挂起.投递):
                自身.移除远程事件投递(挂起,客户)
        finally:#等结束的人在收尾后放行
            挂起.完成.set()

    def 关闭远程事件(自身):
        '等挂起的瀑布自己结束。不推取消帧，也不结束代际队列'
        for 挂起 in list(自身.待决远程事件.values()):
            自身.取消远程事件(挂起)

    def 调用一元(自身,端点:str,载荷:object,信号:object,对等:dict)->dict:
        '成功带 value。空结果不带 value。失败折成信封'
        try:
            请求=网关请求工具.构造调用请求(端点,载荷,信号,对等)
            准备=自身.准备调用(请求)
            调用结果=自身.调用已准备(准备)
            return 自身.编码结果(调用结果,准备.描述符['result'])
        except Exception as 错误:
            return 网关错误工具.调用失败(错误)

    def 编码结果(自身,结果值:object,编解码:object)->dict:
        '严格模式走 encode。否则抽出字节附件'
        附件=[]
        路径=[]
        def 写入字节(数据:object,所在路径:list):
            '记一条附件，值的位置写成 null'
            附件.append({'path':list(所在路径),'bytes':bytes(数据)})
            return None
        if isinstance(编解码,dict) and 编解码.get('mode')=='strict':
            编码函数=编解码.get('encode')#严格模式也可以没有 encode
            编码=编码函数(结果值,写入字节) if callable(编码函数) else 结果值
        else:
            #没有 encode 时从根值往下走，字节另记到附件
            祖先=set()
            def 抽取(输入:object,路径键:object)->object:
                'toJSON 只走一次。字节变成附件'
                当前=输入
                if 输入 is not None and 网关对象工具.是对象(输入) and not isinstance(输入,(bytes,bytearray)):
                    转函数=输入.get('toJSON') if isinstance(输入,dict) else getattr(输入,'toJSON',None)
                    if callable(转函数):
                        当前=转函数(路径键)
                if isinstance(当前,(bytes,bytearray)):
                    return 写入字节(当前,路径)
                if 当前 is None or isinstance(当前,(str,bool,int,float)):
                    return 当前

                #同一对象再出现就拒绝。数组和对象各拷一份再往下走
                身份=id(当前)
                if 身份 in 祖先:
                    raise TypeError('网关：RPC 结果出现循环')
                祖先.add(身份)
                if isinstance(当前,list):
                    副本=[]
                    for 下标 in range(len(当前)):
                        副本.append(子项(当前[下标],下标))
                else:
                    副本={}
                    键列表=list(当前.keys()) if isinstance(当前,dict) else list(getattr(当前,'__dict__',{}).keys())
                    for 字段名 in 键列表:
                        字段值=当前[字段名] if isinstance(当前,dict) else getattr(当前,字段名)
                        if 字段名=='toJSON' and callable(字段值):#投影上的 toJSON 不再执行
                            continue
                        抽出=子项(字段值,字段名)
                        副本[字段名]=抽出
                祖先.discard(身份)
                return 副本
            def 子项(子值:object,路径键:object)->object:
                '标量直接返回，对象才入路径'
                if 子值 is None or not 网关对象工具.是对象(子值):
                    return 子值
                路径.append(路径键)
                try:
                    return 抽取(子值,str(路径键))
                finally:
                    路径.pop()
            编码=抽取(结果值,'value')
        结果={'ok':True,'value':编码}
        if len(附件)>0:
            结果['attachments']=附件
        return 结果

    def 准备调用(自身,请求:调用请求)->已准备调用:
        '解析描述符、访问、接收方和参数。返回已准备调用对象'
        端点=网关请求工具.拼端点(请求.命名空间,请求.方法)
        网关对等工具.断言存活(请求.对等,端点)
        描述符=自身.解析描述符(请求.命名空间,请求.方法,端点)
        参数=请求.参数
        if not 网关对象工具.是普通对象(参数):
            raise 网关错误('gateway/arguments-invalid',端点,'args 必须是普通对象')

        #src-json 与 acceptsUndefined 的字段可以不出现在 args
        期望=set(参数项['wire'] for 参数项 in 描述符['parameters'])
        if 描述符['invocation']['kind']=='context':
            期望.add(描述符['invocation']['wire'])
        多余=[参数键 for 参数键 in 参数 if not isinstance(参数键,str) or 参数键 not in 期望]
        可缺=set()
        for 参数项 in 描述符['parameters']:
            if 参数项['source']=='json' and (参数项.get('acceptsUndefined') is True or 参数项['codec'].get('mode')=='src-json'):
                可缺.add(参数项['wire'])
        缺少=[参数键 for 参数键 in 期望 if 参数键 not in 参数 and 参数键 not in 可缺]
        if len(多余)>0 or len(缺少)>0:
            句子=[]
            if len(缺少)>0:
                句子.append('缺少 '+', '.join(紧凑json编码(参数键) for 参数键 in 缺少))
            if len(多余)>0:
                句子.append('多余 '+', '.join(紧凑json编码(str(参数键)) for 参数键 in 多余))
            raise 网关错误(
                'gateway/arguments-invalid',
                端点,
                'args 字段与描述符不一致：'+'; '.join(句子),
            )

        #json 在这里解码。查找和身份先留着线路值
        校验过的参数={}
        if 描述符['invocation']['kind']=='context':
            校验过的参数[描述符['invocation']['wire']]=参数[描述符['invocation']['wire']]
        for 参数项 in 描述符['parameters']:
            if 参数项['wire'] not in 参数:
                continue
            线路值=参数[参数项['wire']]
            if 参数项['source']=='json':
                校验过的参数[参数项['wire']]=网关请求工具.解码(参数项['codec'],线路值,端点,参数项['wire'])
            else:
                校验过的参数[参数项['wire']]=线路值

        #非所有者先问访问服务。资源无效直接拒绝
        if not 网关对等工具.是否所有者(请求.对等):
            读取器=自身.资源读取器(描述符)
            资源=访问资源工具.调用资源(自身.ctx.typert,读取器,描述符,校验过的参数,None)
            if 资源 is None:
                判定种类='deny'
                判定原因='resource-invalid'
            else:
                判定=自身.ctx.remoteAccess.判定访问(访问请求.从原始({
                    'principal':网关对等工具.主体(请求.对等),
                    'action':描述符['namespace']+'/'+描述符['method'],
                    'resources':资源,
                    'args':校验过的参数,
                }))
                判定种类=判定.种类
                判定原因=判定.原因
            if 判定种类=='deny':
                raise 远程错误(
                    'remote-access/denied',
                    'remote access: '+端点+'：访问被拒绝（'+判定原因+')',
                    {'action':端点,'reason':判定原因},
                )

        #绑定对上之后，按描述符顺序填实参
        接收上下文=自身.解析接收上下文(描述符,校验过的参数,端点)
        接收方=接收上下文.反射.获取服务(描述符['service'])
        if not 网关对象工具.是对象(接收方):
            raise 网关错误(
                'gateway/service-unavailable',
                端点,
                '活动服务 '+紧凑json编码(描述符['service'])+' 不可用',
            )
        原始=网关对象工具.获取原始(接收方)
        绑定值=getattr(原始,'typertRemote',None)
        if 绑定值 is None:
            raise 网关错误(
                'gateway/binding-invalid',
                端点,
                '服务 '+紧凑json编码(描述符['service'])+' 没有可见的 typertRemote 绑定',
            )
        网关请求工具.校验绑定(绑定值,原始,描述符['service'],端点,描述符['namespace'])
        实参=[]
        for 参数项 in 描述符['parameters']:
            实参.append(自身.解析参数(参数项,校验过的参数,端点))

        #方法看不到取消。签名若还留着这一位，只补 None
        信号=None
        上行源=请求.上行 if 请求.上行 is not None else 网关上行工具.空上行()
        上行编解码=描述符['uplink']['codec'] if 描述符.get('uplink') is not None else 源JSON编解码
        调用=网关调用(
            {'namespace':请求.命名空间,'method':请求.方法,'args':参数},
            描述符['service'],
            请求.对等,
            信号,
            上行来源(上行源,请求.上行窗口,上行编解码,端点),
        )
        if 描述符.get('cancellation') is not None:
            实参.append(None)
        调用上下文=接收上下文.扩展({'invocation':调用})
        调用接收方=调用上下文.反射.获取服务(描述符['service'])
        实现名=描述符['implementation'] if 描述符.get('implementation') is not None else 描述符['method']
        方法=getattr(调用接收方,实现名,None)
        if not callable(方法):
            raise 网关错误(
                'gateway/method-unavailable',
                端点,
                '活动服务 '+紧凑json编码(描述符['service'])+' 没有可调用方法 '+紧凑json编码(实现名),
            )
        return 已准备调用(端点,描述符,调用接收方,tuple(实参),方法,调用)

    def 资源读取器(自身,描述符:dict)->object|None:
        '从根服务类上的远程标记读 resources。没有则 None'
        接收方=网关对象工具.获取原始(自身.ctx.反射.获取服务(描述符['service']))
        if not 网关对象工具.是对象(接收方):
            return None
        成员=描述符['implementation'] if 描述符.get('implementation') is not None else 描述符['method']
        for 标记 in 远程标记工具.列出(接收方):
            if 标记['method']==成员:
                return 标记.get('resources')
        return None

    def 解析描述符(自身,命名空间:str,方法:str,端点:str)->dict:
        '有严格定义用之。曾见但已撤回则禁止 SRC'
        严格=自身.ctx.typert.本地.取(端点)
        if 严格 is not None:
            return 严格
        if 自身.ctx.typert.本地.曾见(端点):
            raise 网关错误(
                'gateway/definition-unavailable',
                端点,
                '其严格定义已撤回，禁止回退到 SRC',
            )
        return 自身.解析源描述符(命名空间,方法,端点)

    def 解析源描述符(自身,命名空间:str,方法:str,端点:str)->dict:
        '多个服务导出同一端点则歧义'
        #只收下命名空间和导出名都对上的活动服务
        候选=[]
        for 服务键,定义 in 自身.ctx.反射.属性表.items():
            if 定义.get('类型')!='服务':
                continue
            接收方=网关对象工具.获取原始(自身.ctx.反射.获取服务(服务键))
            if not 网关对象工具.是对象(接收方):
                continue
            绑定记录=getattr(接收方,'typertRemote',None)
            if 绑定记录 is None:
                continue
            绑定=网关请求工具.校验绑定(绑定记录,接收方,服务键,端点)
            if 绑定['namespace']!=命名空间:
                continue
            标记=None
            for 一项 in 远程标记工具.列出(接收方):
                导出名=一项['exportName'] if 'exportName' in 一项 else 一项['method']
                if 导出名==方法:
                    标记=一项
                    break
            if 标记 is None:
                continue
            候选.append(自身.源描述符(绑定,标记,方法,端点))

        #连一个候选都没有时也不能调用
        if len(候选)==0:
            raise 网关错误('gateway/invocation-unavailable',端点,'没有活动的 Remote 方法导出此端点')
        if len(候选)>1:
            名字=sorted(一项['service'] for 一项 in 候选)
            raise 网关错误(
                'gateway/ambiguous-endpoint',
                端点,
                '多个活动服务导出此端点：'+', '.join(名字),
            )
        return 候选[0]

    def 源描述符(自身,绑定:dict,标记:dict,方法:str,端点:str)->dict:
        '从签名读参数名，按 lookup 声明推导来源'
        #沿原型找可调用方法。默认值、剩余参数和重名都拒绝
        实现=None
        for 原型类 in type(绑定['service']).__mro__:
            if 方法 in 原型类.__dict__:
                描述=原型类.__dict__[方法]
                if callable(描述):
                    实现=描述
                break#即使这一层不是函数，也不再往下找
        if 实现 is None:
            raise 网关错误(
                'gateway/method-unavailable',
                端点,
                'Remote 标记没有原型方法 '+紧凑json编码(方法),
            )
        try:
            签名=inspect.signature(实现)
        except (TypeError,ValueError):
            网关请求工具.校验签名(端点,方法)
        名字=[]
        见过=set()
        for 参数 in 签名.parameters.values():
            if 参数.name in ('self','自身'):
                continue
            if 参数.kind not in (inspect.Parameter.POSITIONAL_ONLY,inspect.Parameter.POSITIONAL_OR_KEYWORD):
                网关请求工具.校验签名(端点,方法)
            if 参数.default is not inspect.Parameter.empty:
                网关请求工具.校验签名(端点,方法)
            if 参数.name in 见过:
                网关请求工具.校验签名(端点,方法)
            见过.add(参数.name)
            名字.append(参数.name)
        业务名=名字

        #没有查找声明就用 src-json。线路字段重了就拒绝
        参数列表=[]
        线路=set()
        for 参数名 in 业务名:
            匹配=[声明 for 声明 in 自身.ctx.typert.查找.声明() if 声明['parameter']==参数名]
            if len(匹配)>1:
                raise 网关错误(
                    'gateway/signature-invalid',
                    端点,
                    '参数 '+紧凑json编码(参数名)+' 匹配到多个查找提供方',
                    {'field':参数名},
                )
            if len(匹配)==0:
                参数={'name':参数名,'wire':参数名,'source':'json','codec':{'mode':'src-json'}}
            else:
                命中=匹配[0]
                参数={'name':参数名,'wire':命中['wire'],'source':'lookup','lookup':命中['key'],'codec':{'mode':'src-json'}}
            if 参数['wire'] in 线路:
                raise 网关错误(
                    'gateway/signature-invalid',
                    端点,
                    '多个参数使用线路字段 '+紧凑json编码(参数['wire']),
                    {'field':参数['wire']},
                )
            线路.add(参数['wire'])
            参数列表.append(参数)

        #上下文 wire 不能占用参数字段
        接收={'kind':'direct'}
        if 标记['invocation']['kind']=='context':
            提供方=自身.ctx.typert.上下文面.取宿主(标记['invocation']['context'])
            if 提供方 is None:
                raise 网关错误(
                    'gateway/context-unavailable',
                    端点,
                    '上下文提供方 '+紧凑json编码(标记['invocation']['context'])+' 不可用',
                )
            if 提供方['wire'] in 线路:
                raise 网关错误(
                    'gateway/signature-invalid',
                    端点,
                    'Context 身份与线路字段冲突 '+紧凑json编码(提供方['wire']),
                    {'field':提供方['wire']},
                )
            接收={
                'kind':'context',
                'context':标记['invocation']['context'],
                'wire':提供方['wire'],
                'codec':{'mode':'src-json'},
            }

        #标识写成 src:服务键#端点。导出名不同才记下实现名
        描述符={
            'id':'src:'+绑定['serviceKey']+'#'+端点,
            'service':绑定['serviceKey'],
            'namespace':绑定['namespace'],
            'method':方法,
            'invocation':接收,
            'parameters':参数列表,
            'result':{'mode':'src-json'},
        }
        if 标记['method']!=方法:
            描述符['implementation']=标记['method']
        if 标记.get('mode') is not None:
            描述符['mode']=标记['mode']
        return 描述符

    def 解析接收上下文(自身,描述符:dict,参数:dict,端点:str)->上下文:
        '直接调用用网关自己的上下文'
        if 描述符['invocation']['kind']=='direct':
            return 自身.ctx

        #宿主适配器必须在，wire 和严格类型要与定义一致
        调用=描述符['invocation']
        提供方=自身.ctx.typert.上下文面.取宿主(调用['context'])
        if 提供方 is None:
            raise 网关错误(
                'gateway/context-unavailable',
                端点,
                '上下文提供方 '+紧凑json编码(调用['context'])+' 不可用',
            )
        编解码=调用['codec']
        if 提供方['wire']!=调用['wire'] or (编解码.get('mode')=='strict' and 提供方.get('wireTypeSymbol')!=编解码.get('typeSymbol')):
            raise 网关错误(
                'gateway/provider-mismatch',
                端点,
                '上下文提供方 '+紧凑json编码(调用['context'])+' 与其严格定义不一致',
                {'field':调用['wire']},
            )
        身份=网关请求工具.解码(编解码,参数[调用['wire']],端点,调用['wire'])

        #远程失败原样抛出，其它折成上下文失败
        try:
            上下文=提供方['resolve'](身份)
        except Exception as 原因:
            if 取远程错误(原因) is not None:
                raise
            raise 网关错误(
                'gateway/context-failed',
                端点,
                '上下文提供方 '+紧凑json编码(调用['context'])+' 失败',
                {'cause':原因,'field':调用['wire']},
            )
        if 上下文 is None:
            raise 网关错误(
                'gateway/context-not-found',
                端点,
                '上下文提供方 '+紧凑json编码(调用['context'])+' 没有解析出所请求的身份',
                {'field':调用['wire']},
            )
        return 上下文

    def 解析参数(自身,参数描述:dict,参数:dict,端点:str)->object:
        '缺席的 json 可以省略。lookup 必须出现'
        if 参数描述['wire'] not in 参数:
            return None
        if 参数描述['source']=='json':#准备阶段已经解码，这里直接用
            return 参数[参数描述['wire']]

        #查找到这里才解身份。提供方、wire 和严格类型必须一致
        查找值=网关请求工具.解码(参数描述['codec'],参数[参数描述['wire']],端点,参数描述['wire'])
        提供方键=参数描述.get('lookup')
        if 提供方键 is None:
            raise 网关错误(
                'gateway/lookup-unavailable',
                端点,
                '查找参数 '+紧凑json编码(参数描述['name'])+' 没有提供方键',
                {'field':参数描述['wire']},
            )
        提供方=自身.ctx.typert.查找.取(提供方键)
        if 提供方 is None:
            raise 网关错误(
                'gateway/lookup-unavailable',
                端点,
                '查找提供方 '+紧凑json编码(提供方键)+' 不可用',
                {'field':参数描述['wire']},
            )
        if 提供方['wire']!=参数描述['wire'] or (参数描述['codec'].get('mode')=='strict' and 提供方.get('wireTypeSymbol')!=参数描述['codec'].get('typeSymbol')):
            raise 网关错误(
                'gateway/provider-mismatch',
                端点,
                '查找提供方 '+紧凑json编码(提供方键)+' 与其严格定义不一致',
                {'field':参数描述['wire']},
            )

        #远程错误原样抛出，解析到空算找不到
        try:
            解析值=提供方['resolve'](查找值)
        except Exception as 原因:
            if 取远程错误(原因) is not None:
                raise
            raise 网关错误(
                'gateway/lookup-failed',
                端点,
                '查找提供方 '+紧凑json编码(提供方键)+' 失败',
                {'cause':原因,'field':参数描述['wire']},
            )
        if 解析值 is None:
            raise 网关错误(
                'gateway/lookup-not-found',
                端点,
                '查找提供方 '+紧凑json编码(提供方键)+' 没有解析出所请求的身份',
                {'field':参数描述['wire']},
            )
        return 解析值

default=网关服务
