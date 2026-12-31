'会话列表用的变更请求状态。第一条流开始，最后一条流结束'
from __future__ import annotations
lazy import hashlib
lazy import queue
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from ....存储.存储域 import 域声明,域表
lazy from ....内核.智能体循环 import 中止错误
__all__=['变更请求状态域','计算存储键','变更请求状态']

class 状态模式:
    '列表状态的字段。不合格就抛'
    def parse(自身,状态值:object)->dict:
        '校验并返回原对象'
        if not isinstance(状态值,dict):
            raise ValueError('state')
        if not isinstance(状态值.get('url'),str) or len(状态值['url'])==0:
            raise ValueError('url')
        编号=状态值.get('number')
        if isinstance(编号,bool) or not isinstance(编号,int) or 编号<=0:
            raise ValueError('number')
        if not isinstance(状态值.get('title'),str):
            raise ValueError('title')
        if 状态值.get('state') not in ('open','merged','closed'):
            raise ValueError('state')
        if not isinstance(状态值.get('draft'),bool):
            raise ValueError('draft')
        if 状态值.get('checksRollup') not in ('none','pending','success','failure'):
            raise ValueError('checksRollup')
        if 状态值.get('reviewDecision') not in ('none','review-required','approved','changes-requested'):
            raise ValueError('reviewDecision')
        if 状态值.get('mergeability') not in ('mergeable','conflicting','unknown'):
            raise ValueError('mergeability')
        return 状态值


变更请求状态域=域声明(
    名称='forge_panel_change_requests',
    版本=1,
    表声明项=(('states',域表(状态模式())),),
    布局='per-record',
    坏记录策略='backup-and-skip',
)


def 计算存储键(网址:str)->str:
    '网址的 SHA-256，当作存储键'
    return hashlib.sha256(网址.encode('utf-8')).hexdigest()


def 提取列表状态(快照:dict,网址:str)->dict:
    '从完整快照里取出列表要的字段'
    return {
        'url':网址,
        'number':快照['ref']['number'],
        'title':快照['title'],
        'state':快照['state'],
        'draft':快照['draft'],
        'checksRollup':快照['checksRollup'],
        'reviewDecision':快照['reviewDecision'],
        'mergeability':快照['mergeability'],
    }


def 判断状态相同(左侧:dict|None,右侧:dict)->bool:
    '列表字段都一样就不必再写、再推'
    if 左侧 is None:
        return False
    return 左侧['title']==右侧['title'] and 左侧['state']==右侧['state'] and 左侧['draft']==右侧['draft'] and 左侧['checksRollup']==右侧['checksRollup'] and 左侧['reviewDecision']==右侧['reviewDecision'] and 左侧['mergeability']==右侧['mergeability'] and 左侧['number']==右侧['number']


class 读者:
    '一条流还没被取走的变更，按网址合并'
    def __init__(自身,允许:可调用,信号:object):
        '记下准入和结束信号'
        自身.允许=允许
        自身.信号=信号
        自身.待定={}
        自身.队列=queue.Queue()
        自身.结束了=False
        自身.互斥锁=threading.Lock()

    def 推入(自身,状态:dict):
        '记下这一网址的最新状态，并叫醒读取方'
        with 自身.互斥锁:
            if 自身.结束了:
                return
            自身.待定[状态['url']]=状态
            自身.队列.put(True)

    def 结束(自身):
        '不再产出。读取方看到结束'
        with 自身.互斥锁:
            自身.结束了=True
            自身.待定.clear()
            自身.队列.put(None)

    def 获取帧(自身)->dict|None:
        '取出一批变更。结束时 None'
        while not 自身.结束了:
            try:
                记号=自身.队列.get(timeout=0.05)
            except queue.Empty:
                continue
            if 记号 is None or 自身.结束了:
                return None
            with 自身.互斥锁:
                if len(自身.待定)==0:
                    continue
                状态=list(自身.待定.values())
                自身.待定={}
            return {'type':'changed','states':状态}
        return None


class 一轮:
    '一次运行：已存状态、谁绑定了什么，以及轮询'
    def __init__(自身,来源:dict,读者表:set,存储:dict):
        '先装上已存状态，再订阅绑定变化'
        自身.来源=来源
        自身.读者表=读者表
        自身.存储=存储
        自身.状态表={}
        自身.会话于={}
        自身.网址于={}
        自身.轮询={}
        自身.启动绑定={}
        自身.正在启动=True
        自身.已停=False
        自身.写入门=set()
        自身.互斥锁=threading.Lock()
        for 存储键名,状态 in 存储['table'].entries():
            自身.状态表[状态['url']]=状态
        自身.停止绑定=来源['onBindings'](自身._绑定到来)

    def _绑定到来(自身,标识:str,网址表:list):
        '启动期间先攒着，列表读完后再盖上去'
        if 自身.正在启动:
            自身.启动绑定[标识]=网址表
        else:
            自身._绑定(标识,网址表)

    def 开始(自身,信号:object):
        '列出会话。列举期间来的绑定盖过初始快照'
        列出=自身.来源['sessions'](信号)
        更新=自身.启动绑定
        for 会话 in 列出:
            网址=更新[会话['id']] if 会话['id'] in 更新 else 会话['urls']
            if 网址 is not None:
                自身._绑定(会话['id'],网址)
        自身.正在启动=False
        for 标识,网址 in list(更新.items()):
            自身._绑定(标识,网址)
        更新.clear()
        if any(会话['urls'] is None for 会话 in 列出):
            return
        for 网址 in list(自身.状态表):
            if 网址 in 自身.会话于:
                continue
            del 自身.状态表[网址]
            自身._写入(lambda 删除键=计算存储键(网址):自身.存储['table'].pop(删除键,None))

    def 列出可见状态(自身,允许:可调用)->list:
        '这个读取方能看见的、已经知道的状态'
        结果=[]
        for 网址,标识表 in 自身.会话于.items():
            状态=自身.状态表.get(网址)
            if 状态 is not None and any(允许(标识) for 标识 in 标识表):
                结果.append(状态)
        return 结果

    def 停止(自身):
        '停订阅和轮询，等已接受的写入，再关存储'
        自身.已停=True
        if callable(自身.停止绑定):
            自身.停止绑定()
        for 停止函数 in list(自身.轮询.values()):
            if callable(停止函数):
                停止函数()
        自身.轮询.clear()
        with 自身.互斥锁:
            门表=list(自身.写入门)
        for 完成门 in 门表:
            完成门.wait()
        自身.存储['close']()

    def _绑定(自身,标识:str,网址表:list):
        '一个会话的可见绑定变了。没人绑了就停轮询'
        下一=set(网址表)
        先前=自身.网址于.get(标识,set())
        自身.网址于[标识]=下一
        for 网址 in 先前:
            if 网址 in 下一:
                continue
            标识表=自身.会话于.get(网址)
            if 标识表 is not None:
                标识表.discard(标识)
                if len(标识表)==0:
                    del 自身.会话于[网址]
                    停止函数=自身.轮询.pop(网址,None)
                    if callable(停止函数):
                        停止函数()
        for 网址 in 下一:
            if 网址 in 先前:
                continue
            标识表=自身.会话于.get(网址)
            if 标识表 is None:
                标识表=set()
                自身.会话于[网址]=标识表
            标识表.add(标识)
            状态=自身.状态表.get(网址)
            if 状态 is not None:
                for 读者 in list(自身.读者表):
                    if 读者.允许(标识):
                        读者.推入(状态)
            自身._轮询(网址,标识表)

    def _轮询(自身,网址:str,标识表:set):
        '订阅一个已绑定的变更请求。标识表在轮询之后仍然活着'
        if 网址 in 自身.轮询:
            return
        引用=自身.来源['refOf'](网址)
        if 引用 is None:
            return

        def 监听(更新:object):
            '失败留着上一次成功的状态'
            if isinstance(更新,dict) and 'failure' in 更新:
                return
            自身._落定(网址,标识表,提取列表状态(更新['snapshot'],网址))

        自身.轮询[网址]=自身.来源['watch'](引用,监听)

    def _落定(自身,网址:str,标识表:set,状态:dict):
        '写入内存和存储，并推给看得到这个会话的读取方'
        if 自身.已停 or 判断状态相同(自身.状态表.get(网址),状态):
            return
        自身.状态表[网址]=状态
        def 持久写():
            '把这条状态写进域表'
            自身.存储['table'][计算存储键(网址)]=状态
        自身._写入(持久写)
        for 读者 in list(自身.读者表):
            if any(读者.允许(标识) for 标识 in 标识表):
                读者.推入(状态)

    def _写入(自身,操作:可调用):
        '耐久写入失败只报告，状态仍留在内存里'
        完成门=threading.Event()
        with 自身.互斥锁:
            自身.写入门.add(完成门)

        def 跑写入():
            '写完就从待等集合里拿走'
            try:
                操作()
            except Exception as 错误:
                自身.来源['report'](错误)
            finally:
                完成门.set()
                with 自身.互斥锁:
                    自身.写入门.discard(完成门)

        threading.Thread(target=跑写入, daemon=True).start()


class 变更请求状态:
    '所有流共用一次运行。最后一条流结束时停轮询并关存储'
    def __init__(自身,来源:dict):
        '记下列举、订阅和存储从哪来'
        自身.来源=来源
        自身.读者=set()
        自身.互斥锁=threading.Lock()
        自身.已拆除=False
        自身.运行=None
        自身.停止中=threading.Event()
        自身.停止中.set()

    def 流出状态(自身,允许:可调用,信号:object):
        '先给出已知状态，再给出变化。枢纽拆除时结束'
        if 自身.已拆除:
            return
        读者=读者(允许,信号)
        with 自身.互斥锁:
            自身.读者.add(读者)
        try:
            运行=自身._确保运行()
            if 运行 is None or 读者.结束了:
                return
            yield {'type':'baseline','states':运行.列出可见状态(允许)}
            while not 读者.结束了 and not 自身.已拆除:
                数据帧=读者.获取帧()
                if 数据帧 is None:
                    return
                yield 数据帧
        finally:
            读者.结束()
            with 自身.互斥锁:
                自身.读者.discard(读者)
                空了=len(自身.读者)==0
            if 空了:
                自身._停止运行()

    def 拆除(自身):
        '结束每一条流，停轮询，并等到启动、写入和关存储结束'
        自身.已拆除=True
        for 读者 in list(自身.读者):
            读者.结束()
        自身._停止运行()

    def _确保运行(自身)->一轮|None:
        '第一条流打开存储并列出会话。后来的流等同一次启动'
        with 自身.互斥锁:
            if 自身.运行 is not None:
                盒子=自身.运行
            else:
                盒子={'运行':None,'错误':None,'门':threading.Event(),'停止':threading.Event()}
                自身.运行=盒子
                threading.Thread(target=自身._启动, args=(盒子,), daemon=True).start()
        盒子['门'].wait()
        if 盒子['错误'] is not None:
            raise 盒子['错误']
        return 盒子['运行']

    def _启动(自身,盒子:dict):
        '等上一轮关完存储，再打开并列出'
        自身.停止中.wait()
        存储=None
        运行=None
        try:
            存储=自身.来源['open']()
            运行=一轮(自身.来源,自身.读者,存储)
            运行.开始(盒子['停止'])
            盒子['运行']=运行
        except BaseException as 错误:
            盒子['错误']=错误
            if 运行 is not None:
                try:
                    运行.停止()
                except Exception as 停止错误:#收尾失败不覆盖启动错误，但必须留痕
                    自身.来源['report'](停止错误,'forge-panel: 启动失败后停止这一轮失败')
            elif 存储 is not None:
                try:
                    存储['close']()
                except Exception as 关闭错误:#同上
                    自身.来源['report'](关闭错误,'forge-panel: 启动失败后关闭存储失败')
        finally:
            盒子['门'].set()

    def _停止运行(自身):
        '中止启动并等到这一轮停干净。下一轮会等存储关上'
        with 自身.互斥锁:
            当前=自身.运行
            自身.运行=None
        if 当前 is None:
            return
        自身.停止中.clear()
        当前['停止'].set()

        def 停掉这一轮():
            '等启动结束再停这一轮'
            当前['门'].wait()
            运行=当前['运行']
            if 运行 is not None:
                try:
                    运行.停止()
                except Exception as 停止错误:#拆除路径不抛，但必须留痕
                    自身.来源['report'](停止错误,'forge-panel: 停止这一轮失败')
            自身.停止中.set()

        if threading.current_thread() is threading.main_thread():
            threading.Thread(target=停掉这一轮, daemon=True).start()
            自身.停止中.wait()
        else:
            停掉这一轮()
