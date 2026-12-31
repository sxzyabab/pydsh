'字节流面与 TLS-PSK 认证流。PSK-AES256-GCM-SHA384 的线协议与上游一致'
from __future__ import annotations
lazy import socket,threading
lazy from collections.abc import Callable as 可调用
lazy from OpenSSL import SSL#标准库 ssl 没有服务端 PSK
lazy from .异常 import ssh错误

__all__=['流面','套接字流','文件流','客户端认证流','服务端认证流','一次性门','流关闭工具']

流身份=b'dsh-stream'#PSK 身份，两端必须一致
套件='PSK-AES256-GCM-SHA384'#唯一允许的密码套件，没有未认证回落


class 一次性门:
    '只跑一次；失败留给后来的调用者重抛'
    def __init__(自身):
        '还没人进入'
        自身._锁=threading.Lock()#只让一个线程判定自己是不是第一个
        自身._结束=threading.Event()
        自身._错误=None
        自身._已进入=False

    def 等到结束(自身):
        '只在已经有人进入时才等到那次结束。失败则重新抛出'
        if not 自身._已进入:
            return
        自身._结束.wait()
        if 自身._错误 is not None:
            raise 自身._错误

    def 执行(自身,工作:可调用,*位置参数:object)->object:
        '返回第一次调用的结果；后来者等到结束返回 None，失败则重新抛出'
        with 自身._锁:
            本线程执行=not 自身._已进入
            自身._已进入=True
        if not 本线程执行:
            自身._结束.wait()
            if 自身._错误 is not None:
                raise 自身._错误
            return None
        try:
            return 工作(*位置参数)
        except BaseException as 错误:
            自身._错误=错误
            raise
        finally:
            自身._结束.set()


class 流关闭工具:
    '等到一组流的 close 到达'

    @staticmethod
    def 等待流关闭(流列表:list,关闭它们:bool=False):
        '给每个还开着的流挂一次 close 门，然后逐个等到 close 到达。关闭它们 为真时顺手毁掉'
        门列表=[]
        for 流 in 流列表:
            if not 流.已关:
                结束门=threading.Event()
                def 已关(*参数:object,结束门:object=结束门):
                    'close 到了'
                    结束门.set()
                流.监听一次('close',已关)
                门列表.append(结束门)
            if 关闭它们:
                流.销毁()
        for 结束门 in 门列表:
            结束门.wait()

class 流面:
    '把一条流收成 协议.py 与转发线程所用的读/写/关闭面'
    def __init__(自身):
        '空事件表，未关闭'
        自身._监听={'error':[],'close':[],'connect':[],'data':[],'drain':[],'secureConnect':[],'end':[]}
        自身.已关=False

    def 登记监听(自身,事件:str,回调:可调用)->流面:
        '追加监听'
        自身._监听[事件].append(回调)
        return 自身

    def 监听一次(自身,事件:str,回调:可调用)->流面:
        '触发一次后摘掉'
        def 一次(*参数:object):
            '摘掉后再调'
            自身.摘监听(事件,一次)
            回调(*参数)
        自身.登记监听(事件,一次)
        return 自身

    def 摘监听(自身,事件:str,回调:可调用)->流面:
        '移除一个监听'
        监听表=自身._监听[事件]
        if 回调 in 监听表:
            监听表.remove(回调)
        return 自身

    def 派发(自身,事件:str,*参数:object):
        '派发已登记监听'
        for 回调 in list(自身._监听[事件]):
            回调(*参数)

    def 报错并关(自身,错误:object):
        '先报错再通知关闭。重复调用无效'
        if 自身.已关:
            return
        自身.已关=True
        自身.派发('error',错误 if isinstance(错误,BaseException) else ssh错误(str(错误)))
        自身.派发('close')

    def 通知关闭(自身):
        '只通知关闭。重复调用无效'
        if 自身.已关:
            return
        自身.已关=True
        自身.派发('close')

    def 转发到(自身,目标:流面,结束后半关:bool=True)->流面:
        '后台把读到的字节写到目标，读完按需半关目标写方向'
        def 转发():
            '直到结束'
            try:
                while True:
                    数据块=自身.读(65536)
                    if not 数据块:
                        break
                    目标.写(数据块)
                if 结束后半关:
                    目标.结束写()
            except (OSError,ssh错误):
                return#这一路停下，不毁对方
        线程=threading.Thread(target=转发)
        线程.daemon=True
        线程.start()
        return 目标

class 套接字流(流面):
    '写串行，读阻塞'
    def __init__(自身,套接字对象:object):
        '记下已连接套接字'
        流面.__init__(自身)
        自身.原始=套接字对象#裸套接字，TLS 要接管它的描述符
        自身._写锁=threading.Lock()#协议帧和转发可能同时写

    def 写(自身,字节:bytes)->bool:
        '阻塞写出全部字节'
        with 自身._写锁:
            自身.原始.sendall(字节)
        return True

    def 读(自身,大小:int)->bytes:
        '阻塞读，返回可用字节；空表示对端已关'
        return 自身.原始.recv(大小)

    def 结束写(自身):
        '半关闭写方向'
        try:
            自身.原始.shutdown(socket.SHUT_WR)
        except OSError:
            pass

    def 销毁(自身,错误:object=None):
        '关掉套接字并通知'
        if 自身.已关:
            return
        try:
            自身.原始.close()
        except OSError:
            pass
        if 错误 is not None:
            自身.报错并关(错误)
        else:
            自身.通知关闭()

class 文件流(流面):
    'Popen 管道要关掉文件。标准流只通知，不关进程自己的输入输出'
    def __init__(自身,文件:object,关闭文件:bool=True):
        '不持有操作系统套接字'
        流面.__init__(自身)
        自身._文件=文件
        自身._关闭文件=关闭文件
        自身._写锁=threading.Lock()

    def 写(自身,字节:bytes)->bool:
        '写入文件并立刻送出'
        with 自身._写锁:
            自身._文件.write(字节)
            自身._文件.flush()
        return True

    def 读(自身,大小:int)->bytes:
        '阻塞读文件'
        return 自身._文件.read(大小)

    def 销毁(自身,错误:object=None):
        '通知监听。拥有文件时关掉它'
        if 自身.已关:
            return
        自身.已关=True
        if 自身._关闭文件:
            try:
                自身._文件.close()
            except OSError:
                pass
        if 错误 is not None:
            自身.派发('error',错误 if isinstance(错误,BaseException) else ssh错误(str(错误)))
        自身.派发('close')

    def 结束写(自身):
        '拥有文件时关掉写端。标准流保持打开'
        if not 自身._关闭文件:
            return
        try:
            自身._文件.close()
        except OSError:
            pass

class 认证流(流面):
    '握手完成后每条字节都受 AEAD 保护；密钥从不作为流前缀发送'
    def __init__(自身,底层:套接字流,连接:object):
        '底层是套接字流，连接是已完成握手的 SSL.Connection'
        流面.__init__(自身)
        自身._底层=底层
        自身._连接=连接
        def 底层出错(错误:object=None):
            '对端断开或底层出错时让本流也关掉'
            自身.报错并关(错误 if 错误 is not None else ssh错误('SSH 流被对端关闭'))
        def 底层关():
            '底层关了本流也关'
            自身.通知关闭()
        底层.登记监听('error',底层出错)
        底层.监听一次('close',底层关)

    def 读(自身,大小:int)->bytes:
        '阻塞读已解密字节；空表示对端已关'
        if 自身.已关:
            return b''
        try:
            return 自身._连接.recv(大小)
        except (SSL.ZeroReturnError,SSL.SysCallError,SSL.Error,OSError):
            自身.通知关闭()
            return b''

    def 写(自身,字节:bytes)->bool:
        '写出明文，由 TLS 记录层加密'
        if 自身.已关:
            raise ssh错误('SSH 流已经关闭')
        try:
            自身._连接.sendall(字节)
        except (SSL.Error,OSError) as 错误:
            自身.报错并关(ssh错误('SSH 流写入失败：'+str(错误)))
            raise ssh错误('SSH 流写入失败') from None
        return True

    def 结束写(自身):
        '半关闭写方向：发一次 close_notify 就返回，不等对端回应'
        if 自身.已关:
            return
        try:#第一次 shutdown 只发告警，不阻塞等对端
            自身._连接.shutdown()
        except (SSL.Error,OSError):
            pass

    def 销毁(自身,错误:object=None):
        '关闭底层套接字并通知。不再发 close_notify，避免重复 shutdown'
        if 自身.已关:
            return
        自身.已关=True#先记下，底层关闭回调才不会重入
        自身._底层.销毁(错误)
        if 错误 is not None:
            自身.派发('error',错误 if isinstance(错误,BaseException) else ssh错误(str(错误)))
        自身.派发('close')

def 不校验(*参数:object)->bool:
    'PSK 没有证书，校验回调只占位'
    return True

def _新建上下文()->object:
    '固定套件的 TLS 1.2 上下文：无证书，身份只由 PSK 证明'
    上下文=SSL.Context(SSL.TLS_METHOD)#角色由随后的 connect 或 accept 决定
    上下文.set_min_proto_version(SSL.TLS1_2_VERSION)
    上下文.set_max_proto_version(SSL.TLS1_2_VERSION)
    上下文.set_cipher_list(套件.encode('ascii'))
    上下文.set_verify(SSL.VERIFY_NONE,不校验)
    return 上下文

def _握手(连接:object,超时毫秒:int,底层:套接字流):
    '在线程里握手，超时就关裸套接字把阻塞读打断'
    盒子={'错误':None}
    完成=threading.Event()
    def 跑():
        '阻塞到握手自己结束'
        try:
            连接.do_handshake()
        except BaseException as 错误:
            盒子['错误']=错误
        finally:
            完成.set()
    线程=threading.Thread(target=跑)
    线程.daemon=True
    线程.start()
    if not 完成.wait(超时毫秒/1000.0):
        try:
            底层.原始.close()#只关裸套接字，不动事件面
        except OSError:
            pass
        完成.wait()
        raise ssh错误('SSH 流认证超时')
    if 盒子['错误'] is not None:
        raise ssh错误('SSH 流认证失败')#不把底层原因漏出去

def 客户端认证流(底层:套接字流,能力:str,超时毫秒:int)->认证流:
    '客户端侧握手，成功后返回认证流。能力是 64 位十六进制'
    上下文=_新建上下文()
    def 交密钥(身份提示:object)->tuple:
        '交身份与密钥'
        return 流身份,bytes.fromhex(能力)
    上下文.set_psk_client_callback(交密钥)
    连接=SSL.Connection(上下文,底层.原始)
    连接.set_connect_state()
    _握手(连接,超时毫秒,底层)
    return 认证流(底层,连接)

def 服务端认证流(底层:套接字流,能力:str,超时毫秒:int)->认证流:
    '服务端侧握手，成功后返回认证流。只承认 dsh-stream 身份'
    上下文=_新建上下文()
    def 认身份(身份:object)->bytes|None:
        '身份不符则不交密钥，握手随即失败'
        return bytes.fromhex(能力) if 身份==流身份 else None
    上下文.set_psk_server_callback(认身份)
    连接=SSL.Connection(上下文,底层.原始)
    连接.set_accept_state()
    _握手(连接,超时毫秒,底层)
    return 认证流(底层,连接)
