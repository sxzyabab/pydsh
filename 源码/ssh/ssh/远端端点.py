'流端点、清理盒与进程记录的数据形态，以及端点的建立与关闭'
from __future__ import annotations
lazy import os,socket,secrets,threading
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import ssh错误
lazy from .流安全 import 服务端认证流,套接字流,流关闭工具

__all__=['清理盒','流端点','进程记录','通道名','空模式','端点工具','建立端点']

@数据类
class 清理盒:
    '一次释放或清理的门、错误和值。完成后才读'
    门:object=None
    错误:object=None
    值:object=None

@数据类
class 流端点:
    '一条已监听的流。套接字在握手成功前是 None'
    路径:str
    能力:str
    监听:object
    连接门:object
    连接错误:object=None
    待连接:object=None
    套接字:object=None

@数据类
class 进程记录:
    '一个预留从准备到释放的本地状态'
    请求:object
    目录:str
    端点表:dict
    准备门:object
    释放:object=None
    普通:object=None
    终端:object=None
    启动门:object=None
    启动错误:object=None
    完成门:object=None
    完成值:object=None
    完成错误:object=None

通道名=('stdin','stdout','stderr','control','terminal')

def 空模式(待验:object)->object:
    '须为空'
    if 待验 is not None:
        raise ssh错误('需要 null')
    return 待验

class 端点工具:
    '关闭一条流端点'

    @staticmethod
    def 关闭端点(端点:流端点):
        '先关连接再关监听。调用线程等到每个套接字的 close 已到；删目录前要等它'
        去重=[]
        for 套接字项 in ([端点.套接字] if 端点.套接字 is not None else [])+list(端点.待连接):
            if 套接字项 not in 去重:
                去重.append(套接字项)
        流关闭工具.等待流关闭(去重,关闭它们=True)
        try:
            端点.监听.close()
        except OSError:#监听可能已经关过，再关没有副作用
            pass

def 建立端点(路径:str,准备毫秒:int)->流端点:
    '套接字 0600。认下的连接立即做 PSK 握手，身份不符则握手失败'
    连接门=threading.Event()
    能力=secrets.token_hex(32)#256 位，经管理通道发下去
    监听=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    端点=流端点(路径,能力,监听,连接门,None,set(),None)
    #监听在后台跑，调用方先拿到端点
    def 接受循环():
        '一个连接握手成功后关掉监听'
        监听失败=None
        #0600 的套接字只认下第一个握手成功的连接
        try:
            监听.bind(路径)
            监听.listen(8)
            监听.settimeout(准备毫秒/1000.0)
            while 端点.套接字 is None:
                try:
                    连接,地址=监听.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break
                包装流=套接字流(连接)
                端点.待连接.add(包装流)
                def 已关(套接字:套接字流=包装流):
                    '从未决摘掉'
                    端点.待连接.discard(套接字)
                包装流.监听一次('close',已关)
                try:
                    认证=服务端认证流(包装流,能力,准备毫秒)
                except ssh错误:
                    包装流.销毁()
                    continue
                if 端点.套接字 is not None:
                    认证.销毁(ssh错误('SSH 流端点已经接受过一个客户端'))
                    continue
                端点.套接字=认证
                try:
                    监听.close()
                except OSError:
                    pass
                连接门.set()
        except BaseException as 错误:
            监听失败=错误#只在 finally 里写一次连接错误
        finally:
            if 端点.套接字 is None and not 连接门.is_set():
                端点.连接错误=监听失败 if 监听失败 is not None else ssh错误('SSH 流预留已关闭')
                连接门.set()
    try:
        听线程=threading.Thread(target=接受循环)
        听线程.daemon=True
        听线程.start()
        return 端点
    except BaseException:
        端点工具.关闭端点(端点)
        raise
