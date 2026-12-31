'网关工人用的文本帧 WebSocket 客户端'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import base64
lazy import hashlib
lazy import os
lazy import socket
lazy import ssl
lazy import threading
lazy from urllib.parse import urlsplit

__all__=[]

打开=1

class 网关套接字:
    '文本帧的 WebSocket 客户端。握手不是 101 时记在握手状态上'
    def __init__(自身,网址:str,请求头:dict|None=None):
        '连上并完成升级。失败时握手状态留着，套接字关掉'
        #先记下状态，再按网址连上
        自身.readyState=0
        自身.握手状态=None
        自身._监听={}
        自身._锁=threading.Lock()
        分段=urlsplit(网址)
        安全=分段.scheme=='wss'
        主机=分段.hostname
        端口=分段.port or (443 if 安全 else 80)
        路径=分段.path or '/'
        if 分段.query:
            路径=路径+'?'+分段.query
        原始=socket.create_connection((主机,端口),timeout=10)
        if 安全:
            上下文=ssl.create_default_context()
            原始=上下文.wrap_socket(原始,server_hostname=主机)
        自身._原始=原始

        #发出升级请求
        握手键=base64.b64encode(os.urandom(16)).decode('ascii')
        握手行=[
            'GET '+路径+' HTTP/1.1',
            'Host: '+主机+((':'+str(端口)) if 端口 not in (80,443) else ''),
            'Upgrade: websocket',
            'Connection: Upgrade',
            'Sec-WebSocket-Key: '+握手键,
            'Sec-WebSocket-Version: 13',
        ]
        for 头名,头值 in (请求头 or {}).items():
            握手行.append(头名+': '+头值)
        原始.sendall(('\r\n'.join(握手行)+'\r\n\r\n').encode('ascii'))

        #不是 101 或 Accept 对不上就停在失败
        应答=自身._读到头()
        状态行=应答.split('\r\n',1)[0]
        状态段=状态行.split(' ',2)
        状态=int(状态段[1]) if len(状态段)>1 and 状态段[1].isdigit() else 0
        if 状态!=101:
            自身.握手状态=状态
            自身.readyState=3
            自身._发出('unexpected-response',状态)
            try:
                原始.close()
            except OSError:#对端已关，只是收尾
                pass
            return
        期望=base64.b64encode(hashlib.sha1((握手键+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode('ascii')).digest()).decode('ascii')
        if 'sec-websocket-accept: '+期望.lower() not in 应答.lower():
            自身.readyState=3
            自身._发出('error',RuntimeError('websocket accept mismatch'))
            原始.close()
            return
        自身.readyState=打开
        自身._已开始=False

    def 开始(自身):
        '监听挂上之后再读，避免第一帧丢了'
        if 自身.readyState!=打开 or 自身._已开始:
            return
        自身._已开始=True
        自身._线程=threading.Thread(target=自身._读循环,daemon=True)
        自身._线程.start()

    def on(自身,事件:str,监听:可调用):
        '记下一种事件的监听'
        自身._监听.setdefault(事件,[]).append(监听)

    def _发出(自身,事件:str,*参数:object):
        for 监听 in list(自身._监听.get(事件,[])):
            监听(*参数)

    def _读到头(自身)->str:
        缓冲=b''
        while b'\r\n\r\n' not in 缓冲:
            片段=自身._原始.recv(4096)
            if 片段==b'':
                break
            缓冲=缓冲+片段
            if len(缓冲)>65536:
                break
        return 缓冲.decode('iso-8859-1')

    def send(自身,文本:str|bytes):
        '发送一帧已编码文本'
        if 自身.readyState!=打开:
            return
        数据=文本.encode('utf-8') if isinstance(文本,str) else 文本
        自身._发送(0x1,数据)

    def ping(自身):
        '发一帧 ping'
        if 自身.readyState==打开:
            自身._发送(0x9,b'')

    def close(自身,关闭码:int=1000,原因:str=''):
        '发关闭帧并关掉'
        if 自身.readyState!=打开:
            return
        自身.readyState=2
        载荷=int(关闭码).to_bytes(2,'big')+原因.encode('utf-8')
        try:
            自身._发送(0x8,载荷)
        except OSError:#对端已断，发不出也收尾
            pass
        自身.terminate()

    def terminate(自身):
        '立刻关掉，不再发帧'
        自身.readyState=3
        try:
            自身._原始.close()
        except OSError:#已经关闭
            pass

    def _发送(自身,操作码:int,载荷:bytes):
        掩码=os.urandom(4)
        载荷长=len(载荷)
        帧头=bytes([0x80|操作码])
        if 载荷长<126:
            帧头=帧头+bytes([0x80|载荷长])
        elif 载荷长<65536:
            帧头=帧头+bytes([0x80|126])+载荷长.to_bytes(2,'big')
        else:
            帧头=帧头+bytes([0x80|127])+载荷长.to_bytes(8,'big')
        掩后载荷=bytes(载荷[下标]^掩码[下标%4] for 下标 in range(载荷长))
        with 自身._锁:
            自身._原始.sendall(帧头+掩码+掩后载荷)

    def _读恰(自身,长度:int)->bytes:
        缓冲=b''
        while len(缓冲)<长度:
            片段=自身._原始.recv(长度-len(缓冲))
            if 片段==b'':
                raise OSError('套接字已关闭')
            缓冲=缓冲+片段
        return 缓冲

    def _读循环(自身):
        '收服务器帧。文本交给 message，ping 回 pong'
        try:
            while 自身.readyState==打开:
                #读帧头和载荷
                帧头=自身._读恰(2)
                操作码=帧头[0]&0x0f
                载荷长=帧头[1]&0x7f
                if 载荷长==126:
                    载荷长=int.from_bytes(自身._读恰(2),'big')
                elif 载荷长==127:
                    载荷长=int.from_bytes(自身._读恰(8),'big')
                掩码字节=自身._读恰(4) if 帧头[1]&0x80 else b''
                载荷=自身._读恰(载荷长) if 载荷长 else b''
                if 掩码字节:
                    载荷=bytes(载荷[下标]^掩码字节[下标%4] for 下标 in range(len(载荷)))

                #文本、关闭、ping、pong
                if 操作码==0x1:
                    自身._发出('message',载荷)
                elif 操作码==0x8:
                    关闭码=int.from_bytes(载荷[:2],'big') if len(载荷)>=2 else 1000
                    原因=载荷[2:] if len(载荷)>2 else b''
                    自身.readyState=3
                    自身._发出('close',关闭码,原因)
                    return
                elif 操作码==0x9:
                    自身._发送(0xA,载荷)
                elif 操作码==0xA:
                    自身._发出('pong')
        except Exception as 错误:
            #读失败时通知错误并关掉
            if 自身.readyState!=3:
                自身._发出('error',错误)
                自身._发出('close',1006,b'')
            自身.readyState=3
