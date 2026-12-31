from __future__ import annotations
lazy import os,re,sys,tempfile,shutil,threading,subprocess,time,socket
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
lazy from ...依赖.cordis import 服务
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from .协议 import ssh请求对等,ssh协议版本
lazy from .异常 import ssh错误,远程操作错误,远端可执行文件未找到
lazy from .入口 import 入口工具
lazy from .模式 import (
    握手模式,
    流端点模式,
    前台模式,
    终端活动模式,
    线模式工具,
    信息可空模式,
    路径信息可空模式,
    目录项模式,
    写结果模式,
    编辑结果模式,
)
lazy from .流安全 import (
    客户端认证流,
    套接字流,
    文件流,
    一次性门,
    流关闭工具,
    流面,
)
lazy from . import (
    异常,
    协议,
    模式,
    流安全,
    ssh辅助,
    入口,
    长度前缀帧,
    远端端点,
    远端转发,
    远端启动,
    远端进程,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .模式 import 线流端点,线握手
    from .流安全 import 认证流

__all__=[
    'ssh连接',
    'ssh请求对等','ssh错误','远程操作错误','远端可执行文件未找到','入口工具','流面',
    '握手模式','流端点模式','前台模式','终端活动模式',
    '线模式工具','信息可空模式','路径信息可空模式',
    '目录项模式','写结果模式','编辑结果模式','流关闭工具','单引号工具',
]

主机形态=re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9_.@-]*\Z',re.ASCII)
哈希形态=re.compile(r'^[0-9a-f]{64}\Z',re.ASCII)


class 脚本启动模式(BaseModel):
    '解释器加已校验的引导路径。引导路径与摘要必须成对'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    种类:Literal['script']=Field(alias='kind',description='启动种类')
    解释器:str=Field(alias='interpreter',description='远端解释器的绝对路径')
    引导路径:str|None=Field(None,alias='bootstrapPath',description='引导脚本的绝对路径')
    引导摘要:str|None=Field(None,alias='bootstrapHash',description='引导脚本的 SHA-256')

    @field_validator('解释器')
    @classmethod
    def 核对解释器(类,待验:str)->str:
        '解释器必须是绝对路径'
        if not 待验.startswith('/'):
            raise ValueError('需要绝对路径解释器')
        return 待验

    @field_validator('引导路径')
    @classmethod
    def 核对引导路径(类,待验:str|None)->str|None:
        '给出时必须是绝对路径'
        if 待验 is not None and not 待验.startswith('/'):
            raise ValueError('需要绝对路径 bootstrapPath')
        return 待验

    @field_validator('引导摘要')
    @classmethod
    def 核对引导摘要(类,待验:str|None)->str|None:
        '给出时必须是 64 位小写十六进制'
        if 待验 is not None and 哈希形态.match(待验) is None:
            raise ValueError('需要 bootstrapHash')
        return 待验

    @model_validator(mode='after')
    def 核对成对(自身)->脚本启动模式:
        '两个引导字段必须同时有或同时无'
        if (自身.引导路径 is None)!=(自身.引导摘要 is None):
            raise ValueError('bootstrapPath 与 bootstrapHash 必须成对')
        return 自身


class 内嵌启动模式(BaseModel):
    '可执行文件自带引导'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    种类:Literal['executable']=Field(alias='kind',description='启动种类')


启动模式=Annotated[脚本启动模式|内嵌启动模式,Field(discriminator='种类')]


class ssh配置(BaseModel):
    'SSH 连接的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    主机:str=Field(alias='host',description='OpenSSH 主机别名')
    启动:启动模式=Field(alias='launch',description='脚本或可执行文件两种启动')
    辅助路径:str=Field(alias='helper',description='远端辅助脚本的绝对路径')
    辅助摘要:str=Field(alias='helperHash',description='辅助脚本的 SHA-256')
    工作区:str=Field(alias='workspace',description='远端工作区的绝对路径')
    请求超时毫秒:int=Field(
        30000,alias='requestTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='管理请求的截止')
    最大帧字节:int=Field(
        64*1024*1024,alias='maxFrameBytes',ge=1,le=64*1024*1024,description='一帧的字节上限')
    最大未决:int=Field(128,alias='maxPending',ge=1,le=128,description='普通请求的未决上限')
    租期毫秒:int=Field(30000,alias='leaseMs',ge=3000,le=600000,description='一次租约的时长')

    @field_validator('主机')
    @classmethod
    def 核对主机(类,待验:str)->str:
        '主机别名只认 OpenSSH 的字符集'
        if 主机形态.match(待验) is None:
            raise ValueError('需要 OpenSSH 主机别名')
        return 待验

    @field_validator('辅助路径','工作区')
    @classmethod
    def 核对绝对路径(类,待验:str)->str:
        '辅助与工作区都必须是绝对路径'
        if not 待验.startswith('/'):
            raise ValueError('需要绝对路径')
        return 待验

    @field_validator('辅助摘要')
    @classmethod
    def 核对辅助摘要(类,待验:str)->str:
        '必须是 64 位小写十六进制'
        if 哈希形态.match(待验) is None:
            raise ValueError('需要 helperHash')
        return 待验

class 内嵌启动:
    '可执行文件自带引导'
    def __init__(自身,可执行文件:str):
        '记下远端可执行文件'
        自身.可执行文件=可执行文件

class 脚本启动:
    '解释器加已校验的引导路径'
    def __init__(自身,可执行文件:str,引导路径:str):
        '记下可执行文件与引导路径'
        自身.可执行文件=可执行文件
        自身.引导路径=引导路径

class 单引号工具:
    'POSIX 单引号包裹'

    @staticmethod
    def 单引号(原文:str)->str:
        'POSIX 单引号'
        return "'"+原文.replace("'","'\\''")+"'"

class ssh连接(服务):
    '一局不重连的 SSH 会话。丢失会使全部活动操作失效'
    Config=ssh配置#框架要求的类级配置
    def __init__(自身,上下文:上下文,配置值:ssh配置):
        '校验配置并启动主连接'
        super().__init__(上下文,'ssh')
        #平台不对就拒绝，通过后才登记拆除
        平台=sys.platform
        if 平台!='linux' and not 平台.startswith('linux') and 平台!='darwin':
            raise ssh错误('SSH 运行时需要 POSIX 客户端')
        自身.配置值=配置值
        自身.对等=None
        自身.子进程=None
        自身.子进程已关=threading.Event()
        自身.目录=None
        自身._已关=False
        自身.操作表=set()
        自身._拆除门=一次性门()
        自身.失败=None
        自身.套接字表=set()
        自身.下一套接字=0
        自身.远端=None
        自身.启动错误=None
        def 拆除效果()->可调用:
            '拆除连接'
            def 清理():
                '阻塞到连接拆除结束。Cordis 不会等返回值'
                自身.拆除()
            return 清理
        上下文.副作用(拆除效果,'ssh.connection')
        #hello 失败只记下来，构造函数不把连接拆掉
        try:
            自身._启动()
        except BaseException as 错误:
            自身.启动错误=错误 if isinstance(错误,BaseException) else ssh错误(str(错误))
            自身._失败(自身.启动错误)

    def 初始化(自身):
        '构造时已经完成握手。启动失败则抛出'
        if 自身.启动错误 is not None:
            raise 自身.启动错误

    @property
    def ptc启动(自身)->内嵌启动|脚本启动:
        '脚本部署必须带已验证的引导；可执行文件用内嵌运行时'
        if 自身.远端 is None:
            raise ssh错误('SSH 助手尚未就绪')
        启动=自身.配置值.启动
        if 启动.种类=='executable':
            return 内嵌启动(自身.远端.可执行文件)
        if 启动.引导路径 is None:
            raise ssh错误('SSH PTC 需要已校验的 bootstrapPath 与 bootstrapHash')
        return 脚本启动(自身.远端.可执行文件,启动.引导路径)

    def 请求(自身,方法:str,参数:object,结果模式:可调用,等待:bool=False)->object:
        '调用线程等到经校验的远端结果'
        if 自身.启动错误 is not None:
            raise 自身.启动错误
        自身._断言开着()
        return 自身.对等.请求(方法,参数,结果模式)

    def 连接流(自身,端点:线流端点)->认证流:
        '调用线程等到已握手流。建立中的操作被跟踪，拆除要等它们'
        完成=threading.Event()
        自身.操作表.add(完成)
        try:
            return 自身._建立流(端点)
        finally:
            完成.set()
            自身.操作表.discard(完成)

    def _建立流(自身,端点:线流端点)->认证流:
        '校验路径后 OpenSSH -L 转发，再做 TLS-PSK 握手。返回认证流'
        if 自身.启动错误 is not None:
            raise 自身.启动错误
        自身._断言开着()
        #路径必须落在助手根下，且不能夹进冒号、换行或空字节
        握手=自身.远端
        远端=端点.路径
        根前=握手.根+'/'
        if not 远端.startswith(根前) or re.search(r'[:\r\n\0]',远端) is not None:
            raise ssh错误('SSH 助手返回了无效的流路径')
        本地=os.path.join(自身.目录,'s'+str(自身.下一套接字))
        自身.下一套接字+=1
        转发=本地+':'+远端
        def 取消转发():
            '主控不可用则只删残留。取消命令失败也继续删文件'
            if not 自身._已关:
                自身._控制命令(['-O','cancel','-L',转发])
            if os.path.exists(本地):
                try:
                    os.remove(本地)
                except OSError:#文件可能已经被删掉
                    pass
        #先做 -L 转发，再在本地 Unix 套接字上握手
        自身._控制命令(['-O','forward','-o','ExitOnForwardFailure=yes','-L',转发])
        连接=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        连接.connect(本地)
        套接字对象=套接字流(连接)
        自身.套接字表.add(套接字对象)
        def 已关(*其余:object):
            '摘掉套接字并取消转发。拆除要等到取消结束'
            自身.套接字表.discard(套接字对象)
            结束门=threading.Event()
            自身.操作表.add(结束门)
            try:
                取消转发()
            finally:
                结束门.set()
                自身.操作表.discard(结束门)
        套接字对象.监听一次('close',已关)
        try:
            认证=客户端认证流(套接字对象,端点.能力,自身.配置值.请求超时毫秒)
        except ssh错误:#毁掉底层后，close 回调会取消转发
            套接字对象.销毁()
            raise
        自身.套接字表.add(认证)
        def 流出错(错误:object=None):
            '认证流出错也不拆这条流'
            return
        认证.登记监听('error',流出错)
        def 认证关(*其余:object):
            '从表摘掉'
            自身.套接字表.discard(认证)
        认证.监听一次('close',认证关)
        return 认证

    def 拆除(自身):
        '只跑一次。重复调用等到同一次拆除结束'
        自身._拆除门.执行(自身._拆除一次)

    def _拆除一次(自身):
        '等远端自己结束。close 成功或连接已经失败后才关对等和套接字。不发终止信号'
        关闭错误=None
        def 空结果(待验:object)->object:
            '空'
            return 待验
        可以收尾=自身.失败 is not None or 自身.对等 is None
        #健康时先等远端 close；没等完就不关连接
        if 自身.失败 is None and 自身.对等 is not None:
            try:
                自身.对等.请求('close',{},空结果)
                可以收尾=True
            except Exception as 错误:
                关闭错误=错误
        if 可以收尾:
            自身._已关=True
            if 自身.对等 is not None:
                自身.对等.关闭()
            门列表=[]
            for 套接字对象 in reversed(list(自身.套接字表)):#TLS 在底层套接字前面关
                if not 套接字对象.已关:
                    结束门=threading.Event()
                    def 已关(*参数:object,结束门:object=结束门):
                        'close 到了'
                        结束门.set()
                    套接字对象.监听一次('close',已关)
                    门列表.append(结束门)
                套接字对象.销毁()
            if 自身.子进程 is not None:
                自身.子进程已关.wait()
            for 结束门 in 门列表:
                结束门.wait()
            if 自身.目录 is not None:
                shutil.rmtree(自身.目录,ignore_errors=True)
        elif 自身.子进程 is not None:#close 没等完，套接字留着
            自身.子进程已关.wait()
        #进行中的操作可能又入表，所以按批等到空
        while len(自身.操作表)>0:
            剩余=list(自身.操作表)
            if len(剩余)==0:
                break
            for 结束门 in 剩余:
                结束门.wait()
        if 关闭错误 is not None:
            raise 关闭错误

    def _控制路径(自身)->str:
        'master 路径'
        return os.path.join(自身.目录,'master')

    def _断言开着(自身):
        '关闭中则等到拆除结束。失败则抛出'
        if 自身._已关:
            自身._拆除门.等到结束()
        if 自身.失败 is not None:
            raise 自身.失败

    def _控制命令(自身,参数:list):
        '管理转发。调用线程一直等到命令自己退出；命令失败则抛出'
        命令=['ssh','-S',自身._控制路径(),*参数,自身.配置值.主机]
        结果=subprocess.run(命令,capture_output=True)
        if 结果.returncode!=0:
            raise ssh错误('ssh 控制命令失败')

    def _失败(自身,错误:object):
        '只记下失败。不关对等，不毁套接字，不向 ssh 发终止信号'
        if 自身.失败 is not None:
            return
        自身.失败=错误

    def _启动(自身)->线握手:
        '临时目录、ControlMaster、hello、心跳。成功返回握手结果；同步部分失败直接抛出'
        #临时目录里拉起 ControlMaster
        自身.目录=tempfile.mkdtemp(prefix='dsh-ssh-',dir='/tmp')
        if 自身._已关:
            自身._拆除门.等到结束()
        启动=自身.配置值.启动
        if 启动.种类=='script':
            命令=单引号工具.单引号(启动.解释器)+' '+单引号工具.单引号(自身.配置值.辅助路径)
        else:
            命令=单引号工具.单引号(自身.配置值.辅助路径)
        argv=[
            'ssh','-T','-M','-S',自身._控制路径(),'-o','ControlPersist=no','-o','BatchMode=yes',
            '-o','StrictHostKeyChecking=yes','-o','ForwardAgent=no','-o','ClearAllForwardings=yes',
            自身.配置值.主机,命令,
        ]
        ssh子进程=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        自身.子进程=ssh子进程
        def 等关():
            '子进程退出'
            ssh子进程.wait()
            自身.子进程已关.set()
            自身._失败(ssh错误('SSH 助手已断开；远端结局与清理情况未知'))
        threading.Thread(target=等关,daemon=True).start()
        #stderr 抽干，避免诊断把管道堵住
        def 丢弃错误():
            '消费诊断以免堵管'
            try:
                while True:
                    数据块=ssh子进程.stderr.read(65536)
                    if not 数据块:
                        break
            except OSError:
                pass
        threading.Thread(target=丢弃错误,daemon=True).start()
        对等=ssh请求对等(文件流(ssh子进程.stdout),文件流(ssh子进程.stdin),自身.配置值.最大帧字节,自身.配置值.最大未决)
        自身.对等=对等
        def 对等关(错误:object=None):
            '失败'
            自身._失败(错误 if isinstance(错误,BaseException) else ssh错误(str(错误)))
        对等.关闭回调.append(对等关)
        参数={
            'protocol':ssh协议版本,
            'workspace':自身.配置值.工作区,
            'leaseMs':自身.配置值.租期毫秒,
        }
        if 启动.种类=='script' and 启动.引导路径 is not None:
            参数['bootstrapPath']=启动.引导路径
        #摘要和种类对上之后才开始心跳
        def 握手已回(握手:线握手)->线握手:
            'hello 返回后校验摘要，记下远端身份并开始心跳；摘要不符则抛出'
            if 握手.摘要!=自身.配置值.辅助摘要:
                raise ssh错误('SSH 助手摘要与配置的制品不一致')
            if 握手.种类!=启动.种类:
                raise ssh错误('SSH 助手运行时与配置的 launch 种类不一致')
            引导摘要=启动.引导摘要 if 启动.种类=='script' else None
            if 握手.引导摘要!=引导摘要:
                raise ssh错误('SSH PTC 引导摘要与配置的制品不一致')
            自身.远端=握手
            心跳进行中=False
            def 空结果(待验:object)->object:
                '空'
                return 待验
            def 心跳一次():
                '发一次心跳。失败不关连接'
                nonlocal 心跳进行中
                if 心跳进行中:
                    return
                心跳进行中=True#先标成进行中，再发请求
                try:
                    对等.请求('heartbeat',{},空结果)
                except Exception:
                    pass
                finally:
                    心跳进行中=False
            间隔=自身.配置值.租期毫秒//3
            def 心跳循环():
                '按间隔心跳，直到连接自己失败或拆除结束'
                while 自身.失败 is None:
                    time.sleep(间隔/1000.0)
                    if 自身.失败 is not None:
                        break
                    if 自身._已关:#拆除可能还在跑
                        自身._拆除门.等到结束()
                        break
                    心跳一次()
            心跳线程=threading.Thread(target=心跳循环)
            心跳线程.daemon=True
            心跳线程.start()
            return 握手
        return 握手已回(对等.请求('hello',参数,握手模式))

default=ssh连接#框架入口
