'宿主上复用 Typert Remote 流的 WebSocket。帧由 pywebbridge 的增强 ws 连接收发'
from __future__ import annotations
lazy from collections import deque
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from threading import Condition as 条件变量,Event as 事件门闩,Lock as 互斥锁,Thread as 线程
lazy from ...基础设施.通用工具 import 紧凑json编码,utf8字节数
lazy from ...类型化远程调用.协议 import 远程错误
lazy from .流协议 import 流协议工具

__all__=['远程流复用服务器']

class 网页套接字:
    '已握手的增强 ws 连接适配器。状态只区分打开与已关'
    def __init__(自身,套接字壳:object):
        '壳的原始连接负责收发。读循环等监听挂上再开'
        自身.套接字壳=套接字壳
        自身.连接=套接字壳.原始
        自身.已关闭=False
        自身._监听器表={ }
        自身._写锁=互斥锁()#与关闭互斥

    def 登记监听(自身,事件:str,监听:可调用):
        '登记一个事件监听。事件名仍是 message、close、error、pong'
        自身._监听器表.setdefault(事件,[]).append(监听)

    def 登记一次监听(自身,事件:str,监听:可调用):
        '只调用一次，调用前先摘掉自己'
        def 一次(*参数:object):
            '摘掉自己再调用'
            自身.摘掉监听(事件,一次)
            监听(*参数)
        自身.登记监听(事件,一次)

    def 摘掉监听(自身,事件:str,监听:可调用):
        '按身份摘掉监听'
        监听表=自身._监听器表.get(事件)
        if 监听表 is not None and 监听 in 监听表:
            监听表.remove(监听)

    def _发出(自身,事件:str,*参数:object):
        '同步通知当前监听'
        for 监听 in list(自身._监听器表.get(事件,[])):
            监听(*参数)

    def 开始读(自身):
        '监听挂好之后再拉，避免丢第一条'
        线程(target=自身._读循环,daemon=True).start()#读循环随套接字关闭自行退出，不需要等待它停

    def 发送(自身,文本:str):
        '送一条文本消息。写失败直接抛'
        with 自身._写锁:
            if 自身.已关闭:
                raise RuntimeError('网关：连接已关闭')
            自身.连接.发送(文本)#连接自己组帧

    def 关闭(自身):
        '关掉连接并让壳发出 close。重复调用无效果'
        if 自身.已关闭:
            return
        try:
            with 自身._写锁:#不和发送交错
                自身.连接.关闭()
        except Exception as 关闭错误:
            del 关闭错误#底层关闭失败仍要通知关闭事件
        自身.强行关闭()

    def 强行关闭(自身):
        '不再读写，发出 close'
        if 自身.已关闭:
            return
        自身.已关闭=True
        try:
            自身.套接字壳.destroy()#销毁连接并让壳发出 close
        except Exception as 拆错误:
            del 拆错误#销毁失败仍要通知监听方
        自身._发出('close')

    def _读循环(自身):
        '拉取消息。收到空或出错就拆'
        try:
            while not 自身.已关闭:
                数据=自身.连接.接收()
                if 自身.已关闭:
                    return
                if 数据 is None:#对端关了
                    自身.强行关闭()
                    return
                if isinstance(数据,str):
                    自身._发出('message',数据,False)#文本
                else:
                    自身._发出('message',数据,True)#二进制
        except Exception:#连接断开或坏帧都拆连接
            自身.强行关闭()

@数据类(frozen=True)
class 上行项:
    '队列里的一条上行和它的帧字节数'
    上行载荷:object
    帧字节:int

class 上行收件箱:
    '一条逻辑流的有界上行队列。方法经 invocation.uplink() 来读'
    def __init__(自身,最大字节:int,端点:str):
        '违规时记下失败原因，下次读取抛出'
        自身.最大字节=最大字节
        自身.端点=端点
        自身.队列=deque()
        自身.字节=0
        自身.已结束=False#客户端半关
        自身.已关=False#读者不要了
        自身.已取=False
        自身.失败原因=None
        自身._条件=条件变量()#读者等待

    def __iter__(自身)->上行收件箱:
        '只允许一个消费者'
        if 自身.已取:
            raise RuntimeError('网关：Remote 流上行收件箱已经有消费者')
        自身.已取=True
        return 自身

    def __next__(自身)->object:
        '下一项。结束抛 StopIteration，失败抛原来的错误'
        with 自身._条件:
            while True:
                if 自身.已关:
                    raise StopIteration
                if len(自身.队列)>0:
                    条目=自身.队列.popleft()
                    自身.字节-=条目.帧字节
                    return 条目.上行载荷
                if 自身.失败原因 is not None:
                    raise 自身.失败原因
                if 自身.已结束:
                    raise StopIteration
                自身._条件.wait()

    def 推入(自身,上行值:object,帧字节:int):
        '客户端的一条上行。半关之后或超过上限则失败整条流'
        with 自身._条件:
            if 自身.失败原因 is not None or 自身.已关:
                return
            if 自身.已结束:
                自身._违规(远程错误(
                    'gateway/protocol',
                    '网关：Remote 流上行在结束后又收到一项',
                    {'endpoint':自身.端点},
                ))
                return
            if 自身.字节+帧字节>自身.最大字节:
                自身._违规(远程错误(
                    'gateway/uplink-overflow',
                    f'网关：Remote 流上行超过 {自身.最大字节} 缓冲字节',
                    {'endpoint':自身.端点},
                ))
                return
            自身.队列.append(上行项(上行值,帧字节))
            自身.字节+=帧字节
            自身._条件.notify_all()

    def 结束(自身):
        '客户端半关。重复调用无效果'
        with 自身._条件:
            if 自身.已结束:
                return
            自身.已结束=True
            自身._条件.notify_all()

    def 记为失败(自身,错误:object):
        '下次读取抛出错误，并丢掉缓冲。重复调用无效果'
        with 自身._条件:
            if 自身.失败原因 is not None:
                return
            自身.失败原因=错误
            自身.队列.clear()
            自身.字节=0
            自身._条件.notify_all()

    def 交还(自身):
        '读者不再读。后来的项丢掉'
        with 自身._条件:
            自身.已关=True
            自身.队列.clear()
            自身.字节=0
            自身._条件.notify_all()

    def _违规(自身,错误:object):
        '先失败队列，再让连接中止逻辑流'
        自身.失败原因=错误
        自身.队列.clear()
        自身.字节=0
        自身._条件.notify_all()

class 远程流复用连接:
    '一条物理套接字上的全部逻辑流'
    def __init__(自身,套接字:网页套接字,打开:可调用,失败映射:可调用,收件箱字节:int):
        '打开函数已经绑好对等端'
        自身.套接字=套接字
        自身.打开=打开
        自身.失败映射=失败映射
        自身.收件箱字节=收件箱字节
        自身.流表={ }
        自身._写锁=互斥锁()
        自身._关闭事件=事件门闩()
        自身._泵线程表={ }

    def 登记(自身):
        '在开始读之前挂上套接字事件'
        def 当关闭():
            '套接字没了'
            自身._关闭事件.set()#放开运行
        def 当错误(错误:object=None):
            '出错不拆套接字'
            del 错误#套接字事件可能传入错误对象
            return
        def 当消息(数据:object,是二进制:bool):
            '一帧文本'
            if 是二进制:#必须是文本
                return
            try:
                自身.接收(数据)
            except Exception:#坏帧不关连接
                return
        自身.套接字.登记一次监听('close',当关闭)
        自身.套接字.登记一次监听('error',当错误)
        自身.套接字.登记监听('message',当消息)

    def 运行(自身):
        '阻塞到套接字关闭，然后等逻辑流自己结束'
        自身._关闭事件.wait()
        for 泵线程 in list(自身._泵线程表.values()):
            泵线程.join()

    def 接收(自身,文本:str):
        '分发一帧。已经结束的流上的 item、end、cancel 丢掉。重复 open 关掉套接字'
        报文=流协议工具.解析远程流客户端报文(文本)
        种类=报文['type']
        if 种类=='open':
            自身.打开流(报文)
            return
        if 种类=='item':
            收件箱=自身.流表.get(报文['streamId'])
            if 收件箱 is not None:
                收件箱.推入(报文.get('value'),utf8字节数(文本))
            return
        if 种类=='end':
            收件箱=自身.流表.get(报文['streamId'])
            if 收件箱 is not None:
                收件箱.结束()
            return
        if 种类=='cancel':#不停止正在跑的流
            return
        raise RuntimeError('网关：未知的 Remote 流客户端消息 '+紧凑json编码(报文))

    def 打开流(自身,报文:dict):
        'open 帧。收件箱先建好，紧跟着的 item 不会丢'
        if 报文['streamId'] in 自身.流表:
            raise RuntimeError('网关：重复的 Remote 流标识 '+紧凑json编码(报文['streamId']))
        收件箱=上行收件箱(自身.收件箱字节,报文['endpoint'])
        自身.流表[报文['streamId']]=收件箱
        def 跑():
            '泵下行，结束时摘掉'
            try:
                自身.泵(报文['streamId'],报文['endpoint'],报文['payload'],收件箱)
            finally:#无论成败
                自身.流表.pop(报文['streamId'],None)
                自身._泵线程表.pop(报文['streamId'],None)
        泵线程=线程(target=跑,daemon=True)#不堵接收线程
        自身._泵线程表[报文['streamId']]=泵线程
        泵线程.start()

    def 泵(自身,流标识:str,端点:str,载荷:object,收件箱:上行收件箱):
        '打开业务流并把项写回套接字'
        失败=False
        错误=None
        try:
            样本=紧凑json编码({'type':'item','streamId':流标识,'value':None})#带 null 的样例
            开销=len(样本.encode('utf-8'))-len('null')#去掉值本身
            业务流=自身.打开(端点,载荷,收件箱,{#窗口
                'maxBytes':自身.收件箱字节,
                'frameOverheadBytes':开销,
            })
            for 下行值 in 业务流:
                自身.发送({'type':'item','streamId':流标识,'value':下行值})
        except Exception as 捕获:
            失败=True
            错误=捕获
        收件箱.记为失败(RuntimeError('远程流已结束'))#后来的上行改变不了结局
        if 失败:
            自身.发送失败(流标识,错误)
            return
        try:
            自身.发送({'type':'end','streamId':流标识})
        except Exception as 捕获:#结束帧写不出则改送失败
            自身.发送失败(流标识,捕获)

    def 发送失败(自身,流标识:str,错误:object):
        '套接字还开着才送错误帧。送不出去就关掉这一代'
        if 自身.套接字.已关闭:
            return
        try:
            自身.发送({'type':'error','streamId':流标识,'error':自身.失败映射(错误)})
        except Exception:#终端帧送不出去
            自身.套接字.关闭()

    def 发送(自身,报文:dict):
        '按顺序写一条下行。写完即返回'
        try:
            文本=紧凑json编码(报文)
        except (TypeError,ValueError) as 原因:
            raise RuntimeError('网关：Remote 流项目不能序列化为 JSON') from 原因
        with 自身._写锁:#串行
            if 自身.套接字.已关闭:
                raise RuntimeError('网关：Remote 流套接字已关闭')
            自身.套接字.发送(文本)

class 远程流复用服务器:
    '无独立监听端口。网页服务器把已准入的升级交过来'
    def __init__(自身,打开:可调用,失败映射:可调用,收件箱字节:int):
        '打开、失败映射和每条流的上行上限'
        自身.打开=打开
        自身.失败映射=失败映射
        自身.收件箱字节=收件箱字节

    def 处理升级(自身,请求:object,套接字:object,请求头:object,对等:dict):
        '服务这条已经握完手的套接字。请求和请求头不再参与收发。对等端在升级时定死'
        网页=网页套接字(套接字)
        上下文=对等['ctx']#失败记到对等端的作用域
        try:
            def 绑定寿命()->可调用:
                '对等端离开时关掉套接字'
                def 离开():
                    '对等端离开后关闭连接'
                    网页.关闭()
                return 离开
            上下文.副作用(绑定寿命,'api-gateway: Remote 流套接字已绑定到其 Peer')
        except Exception:
            网页.关闭()
            return
        def 绑定打开(端点:str,载荷:object,上行:object,窗口:object)->object:
            '这条套接字上的流都代表升级时的对等端'
            return 自身.打开(端点,载荷,上行,对等,窗口)
        连接=远程流复用连接(网页,绑定打开,自身.失败映射,自身.收件箱字节)
        连接.登记()#先听再读
        网页.开始读()
        def 跑完():
            '运行到套接字关闭。对等端作用域仍由 effect 持有，离开时再关套接字'
            try:
                连接.运行()
            except Exception as 错误:
                上下文.日志.错误(f'网关：Remote 流连接失败：{错误}')
        线程(target=跑完,daemon=True).start()#不堵升级视图，连接寿命由套接字关闭推动

    def 关闭(自身):
        '没有心跳可停，也不拆还开着的套接字'
        return
