raise RuntimeError('网关目前已冻结,请先向人类询问')

#以下内容暂时不可达。冻结是暂停，不是删除，解冻时只需去掉上面这段守卫
import json,threading
from dataclasses import dataclass as 数据类
from collections import deque
from ...类型化远程调用.协议 import 远程错误
from .流协议 import 解析远程流客户端报文

class 网页套接字:
    'flask_sock 已经握完手的连接。状态只有 1 打开和 3 已关'
    def __init__(自身,套接字壳):
        '壳的原始连接负责收发。读循环等监听挂上再开'
        自身.套接字壳=套接字壳
        自身.连接=套接字壳.原始
        自身.readyState=1
        自身.bufferedAmount=0#已完成的同步写不记缓冲
        自身._监听={ }
        自身._写锁=threading.Lock()#与close互斥

    def on(自身,事件,监听):
        '登记监听。事件名仍是 message、close、error、pong'
        自身._监听.setdefault(事件,[]).append(监听)

    def once(自身,事件,监听):
        '只调用一次'
        def 一次(*参数):
            '摘掉自己再调用'
            自身.off(事件,一次)
            监听(*参数)
        自身.on(事件,一次)

    def off(自身,事件,监听):
        '按身份摘掉'
        监听表=自身._监听.get(事件)
        if 监听表 is not None and 监听 in 监听表:
            监听表.remove(监听)

    def _发出(自身,事件,*参数):
        '同步通知当前监听'
        for 监听 in list(自身._监听.get(事件,[])):
            监听(*参数)

    def 开始读(自身):
        '监听挂好之后再拉，避免丢第一条'
        threading.Thread(target=自身._读循环,daemon=True).start()

    def send(自身,文本,回调=None):
        '送一条消息。回调收到 None 表示写完，收到异常表示写失败'
        try:
            with 自身._写锁:
                if isinstance(文本,str):
                    自身.bufferedAmount=len(文本.encode('utf-8'))#写之前按字节记
                else:
                    自身.bufferedAmount=len(文本)
                自身.连接.发送(文本)#连接自己组帧
                自身.bufferedAmount=0
            if 回调 is not None:
                回调(None)
        except Exception as 错误:
            自身.bufferedAmount=0
            if 回调 is not None:
                回调(错误)
            else:
                raise#交给调用方

    def close(自身,关闭码=1000,原因=''):
        '关掉连接。关闭码与原因不再送出，连接只按它自己的 close 结束'
        if 自身.readyState==3:
            return
        del 关闭码,原因
        try:
            with 自身._写锁:#不和send交错
                自身.连接.关闭()
        except Exception as 关失败:
            del 关失败#仍继续拆
        自身.terminate()

    def terminate(自身):
        '不再读写，发出 close'
        if 自身.readyState==3:
            return
        自身.readyState=3
        try:
            自身.套接字壳.destroy()#关连接并让壳发出close
        except Exception as 拆失败:
            del 拆失败#仍要通知
        自身._发出('close')

    def _读循环(自身):
        '拉取消息。收到空或出错就拆'
        try:
            while 自身.readyState==1:
                数据=自身.连接.接收()
                if 自身.readyState!=1:
                    return
                if 数据 is None:#对端关了
                    自身.terminate()
                    return
                if isinstance(数据,str):
                    自身._发出('message',数据,False)#文本
                else:
                    自身._发出('message',数据,True)#二进制
        except Exception:
            自身.terminate()

@数据类(frozen=True)
class 上行项:
    '队列里的一条上行和它的字节数'
    上行载荷:object
    字节:int

class 上行收件箱:
    '一条逻辑流的有界上行队列。方法经 invocation.uplink() 来读'
    def __init__(自身,最大字节,端点):
        '违规时记下失败，下次读取抛出'
        自身.最大字节=最大字节
        自身.端点=端点
        自身.队列=deque()
        自身.字节=0
        自身.已结束=False#客户端半关
        自身.已关=False#读者不要了
        自身.已取=False
        自身.失败=None
        自身._条件=threading.Condition()#读者等待

    def __iter__(自身):
        '只允许一个消费者'
        if 自身.已取:
            raise RuntimeError('api gateway: Remote 流上行收件箱已经有消费者')
        自身.已取=True
        return 自身

    def __next__(自身):
        '下一项。结束抛 StopIteration，失败抛原来的错误'
        with 自身._条件:
            while True:
                if 自身.已关:
                    raise StopIteration
                if len(自身.队列)>0:
                    条目=自身.队列.popleft()
                    自身.字节-=条目.字节
                    return 条目.上行载荷
                if 自身.失败 is not None:
                    raise 自身.失败
                if 自身.已结束:
                    raise StopIteration
                自身._条件.wait()

    def 推入(自身,上行值,帧字节):
        '客户端的一条上行。半关之后或超过上限则失败整条流'
        with 自身._条件:
            if 自身.失败 is not None or 自身.已关:
                return
            if 自身.已结束:
                自身._违规(远程错误(
                    'gateway/protocol',
                    'api gateway: Remote 流上行在结束后又收到一项',
                    {'endpoint':自身.端点},
                ))
                return
            if 自身.字节+帧字节>自身.最大字节:
                自身._违规(远程错误(
                    'gateway/uplink-overflow',
                    'api gateway: Remote 流上行超过 '+str(自身.最大字节)+' 缓冲字节',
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

    def 记为失败(自身,错误):
        '下次读取抛出错误，并丢掉缓冲。重复调用无效果'
        with 自身._条件:
            if 自身.失败 is not None:
                return
            自身.失败=错误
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

    def _违规(自身,错误):
        '先失败队列，再让连接中止逻辑流'
        自身.失败=错误
        自身.队列.clear()
        自身.字节=0
        自身._条件.notify_all()

class 远程流复用连接:
    '一条物理套接字上的全部逻辑流'
    def __init__(自身,套接字,打开,失败映射,收件箱字节):
        '打开函数已经绑好对等端'
        自身.套接字=套接字
        自身.打开=打开
        自身.失败映射=失败映射
        自身.收件箱字节=收件箱字节
        自身.流表={ }
        自身._写锁=threading.Lock()
        自身._关闭=threading.Event()
        自身._泵={ }

    def 登记(自身):
        '在开始读之前挂上套接字事件'
        def 当关闭():
            '套接字没了'
            自身._关闭.set()#放开运行
        def 当错误():
            '出错不拆套接字'
            return
        def 当消息(数据,是二进制):
            '一帧文本'
            if 是二进制:#必须是文本
                return
            try:
                自身.接收(数据)
            except Exception:#坏帧不关连接
                return
        自身.套接字.once('close',当关闭)
        自身.套接字.once('error',当错误)
        自身.套接字.on('message',当消息)

    def 运行(自身):
        '阻塞到套接字关闭，然后等逻辑流自己结束'
        自身._关闭.wait()
        for 线程 in list(自身._泵.values()):
            线程.join()

    def 接收(自身,文本):
        '分发一帧。已经结束的流上的 item、end、cancel 丢掉。重复 open 关掉套接字'
        报文=解析远程流客户端报文(文本)
        种类=报文['type']
        if 种类=='open':
            自身.打开流(报文)
            return
        if 种类=='item':
            逻辑流=自身.流表.get(报文['streamId'])
            if 逻辑流 is not None:
                逻辑流['收件箱'].推入(报文.get('value'),len(文本.encode('utf-8')))
            return
        if 种类=='end':
            逻辑流=自身.流表.get(报文['streamId'])
            if 逻辑流 is not None:
                逻辑流['收件箱'].结束()
            return
        if 种类=='cancel':#不停止正在跑的流
            return
        raise RuntimeError('api gateway: 未知的 Remote 流客户端消息 '+json.dumps(报文,ensure_ascii=False))

    def 打开流(自身,报文):
        'open 帧。收件箱先建好，紧跟着的 item 不会丢'
        if 报文['streamId'] in 自身.流表:
            raise RuntimeError('api gateway: 重复的 Remote 流 id '+json.dumps(报文['streamId'],ensure_ascii=False))
        收件箱=上行收件箱(自身.收件箱字节,报文['endpoint'])
        活动={'收件箱':收件箱}
        自身.流表[报文['streamId']]=活动
        def 跑():
            '泵下行，结束时摘掉'
            try:
                自身.泵(报文['streamId'],报文['endpoint'],报文['payload'],活动)
            finally:#无论成败
                自身.流表.pop(报文['streamId'],None)
                自身._泵.pop(报文['streamId'],None)
        线程=threading.Thread(target=跑,daemon=True)#不堵接收
        自身._泵[报文['streamId']]=线程
        线程.start()

    def 泵(自身,流标识,端点,载荷,活动):
        '打开业务流并把项写回套接字'
        失败=False
        错误=None
        try:
            样本=json.dumps({'type':'item','streamId':流标识,'value':None},separators=(',',':'))#带null的样例
            开销=len(样本.encode('utf-8'))-len('null')#去掉值本身
            业务流=自身.打开(端点,载荷,活动['收件箱'],None,{#窗口
                'maxBytes':自身.收件箱字节,
                'frameOverheadBytes':开销,
            })
            for 下行值 in 业务流:
                自身.发送({'type':'item','streamId':流标识,'value':下行值})
        except Exception as 捕获:
            失败=True
            错误=捕获
        活动['收件箱'].记为失败(RuntimeError('Remote stream ended'))#后来的上行改变不了结局
        if 失败:
            自身.发送失败(流标识,错误)
            return
        try:
            自身.发送({'type':'end','streamId':流标识})
        except Exception as 捕获:#结束帧写不出则改送失败
            自身.发送失败(流标识,捕获)

    def 发送失败(自身,流标识,错误):
        '套接字还开着才送错误帧。送不出去就关掉这一代'
        if 自身.套接字.readyState!=1:
            return
        try:
            自身.发送({'type':'error','streamId':流标识,'error':自身.失败映射(错误)})
        except Exception:#终端帧送不出去
            自身.套接字.close(1011,'Remote 流失败未能送达')

    def 发送(自身,报文):
        '按顺序写一条下行。写完即返回'
        try:
            文本=json.dumps(报文,separators=(',',':'),ensure_ascii=False)#紧凑
        except (TypeError,ValueError) as 原因:
            raise RuntimeError('api gateway: Remote 流项目不能序列化为 JSON') from 原因
        with 自身._写锁:#串行
            if 自身.套接字.readyState!=1:
                raise RuntimeError('api gateway: Remote 流套接字已关闭')
            自身.套接字.send(文本)

class 远程流复用服务器:
    '无独立监听端口。网页服务器把已准入的升级交过来'
    def __init__(自身,打开,失败映射,收件箱字节):
        '打开、失败映射和每条流的上行上限'
        自身.打开=打开
        自身.失败映射=失败映射
        自身.收件箱字节=收件箱字节

    def 处理升级(自身,请求,套接字,请求头,对等):
        '服务这条已经握完手的套接字。请求和请求头不再参与收发。对等端在升级时定死'
        网页=网页套接字(套接字)
        上下文=对等['ctx'] if isinstance(对等,dict) else 对等.ctx#失败记到对等端
        #对等端已拆时 effect 会失败
        try:
            def 绑定寿命():
                '对等端离开时关掉套接字'
                def 离开():
                    '1001 peer left'
                    网页.close(1001,'peer left')
                return 离开
            释放=上下文.副作用(绑定寿命,'api-gateway: Remote 流套接字已绑定到其 Peer')
        except Exception:
            网页.close(1001,'peer left')
            return
        def 绑定打开(端点,载荷,上行,控制,窗口,对等=对等):
            '这条套接字上的流都代表升级时的对等端'
            return 自身.打开(端点,载荷,上行,对等,控制,窗口)
        连接=远程流复用连接(网页,绑定打开,自身.失败映射,自身.收件箱字节)
        连接.登记()#先听再读
        网页.开始读()
        def 跑完():
            '运行到套接字关闭。对等端作用域仍由 effect 持有，离开时再关套接字'
            try:
                连接.运行()
            except Exception as 错误:
                上下文.日志.错误('[api-gateway] Remote 流连接失败：'+str(错误))
        线程=threading.Thread(target=跑完,daemon=True)#不堵升级
        线程.start()

    def 关闭(自身):
        '没有心跳可停，也不拆还开着的套接字'
        return

__all__=['远程流复用服务器']
