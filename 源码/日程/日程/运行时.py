'根智能体上的提醒：一条线程看日志，到点就发送，不到点就等'
import threading,uuid
from dataclasses import dataclass
from ...基础设施.通用工具 import 当前毫秒
from ...工具.时间 import 毫秒转Z结尾文本
from ...工具.线程调度 import 排期
from .异常 import 日程持久错误
from .领域 import (
    固定频率一条,
    派发变更,
    重放成还有效的提醒,
    拼成固定频率提醒文本,
    拼成提醒文本,
    算出这次该响的时刻,
    时间文字换成毫秒,
)

最长等待毫秒:int=24*60*60*1000

def 提醒消息(文本:str)->dict:
    '收件箱要的用户消息。来源标明是日程插件'
    return {
        'id':str(uuid.uuid4()),
        'role':'user',
        'content':[{'type':'text','text':文本}],
        'source':{'kind':'schedule'},
    }

@dataclass
class 等待决定:
    '还没到点。下次毫秒为空表示后面没有提醒'
    下次毫秒:int|None

@dataclass
class 一次性决定:
    '到期的 after 或 at，只发最早的一条'
    记录:object

@dataclass
class 固定频率决定:
    '到期的 every。接受时间写进派发记录，批次里是每一条这次该响的时刻'
    接受时间:str
    批次:list

def 选出该发的提醒(提醒列表:list,现在:int)->等待决定|一次性决定|固定频率决定:
    '一次性优先于固定频率。都没到期就等到最近的下一次'
    一次性=[]
    固定=[]
    下次=None
    for 序号,记录 in enumerate(提醒列表):
        时刻=时间文字换成毫秒(记录.预定时刻)
        if 时刻 is None:
            continue
        if 时刻<=现在:
            if 记录.种类=='every':
                固定.append((时刻,序号,记录))
            else:
                一次性.append((时刻,序号,记录))
        elif 下次 is None or 时刻<下次:
            下次=时刻
    if len(一次性)>0:
        一次性.sort()
        return 一次性决定(一次性[0][2])
    if len(固定)>0:
        固定.sort()
        批次=[]
        for 时刻,序号,记录 in 固定:
            批次.append(固定频率一条(记录,算出这次该响的时刻(记录,现在).这次))
        return 固定频率决定(毫秒转Z结尾文本(现在),批次)
    return 等待决定(下次)

def 确认已经保存(上下文:object,会话:object)->None:
    '会话持久层必须明确回答已经写完'
    try:
        if not 上下文.sessions.flush(会话):
            raise 日程持久错误()
    except 日程持久错误:
        raise
    except Exception as 错误:
        raise 日程持久错误() from 错误

class 日程运行时:
    '一个根智能体一份。一条线程负责看和发'
    停止事件:threading.Event
    有提醒要看:threading.Event
    线程锁:threading.Lock
    计时器:list|None
    空闲线程:threading.Thread|None
    工作线程:threading.Thread|None
    已请求:bool
    停止中:bool
    已坏:bool
    正在拆:bool
    拆除锁:threading.Lock

    def __init__(自身,上下文:object,智能体:object)->None:
        '先记下来，等调用方请求看一遍'
        自身.上下文=上下文
        自身.智能体=智能体
        自身.停止事件=threading.Event()
        自身.有提醒要看=threading.Event()
        自身.线程锁=threading.Lock()
        自身.计时器=None
        自身.空闲线程=None
        自身.工作线程=None
        自身.已请求=False
        自身.停止中=False
        自身.已坏=False
        自身.正在拆=False
        自身.拆除锁=threading.Lock()

    def 请求看一遍提醒(自身)->None:
        '有变更或空闲了。线程只建一次，之后把事件置上'
        if 自身.停止中 or 自身.已坏:
            return
        自身.取消时器()
        with 自身.线程锁:
            自身.已请求=True
            if 自身.工作线程 is None:
                自身.工作线程=threading.Thread(target=自身.工作循环,daemon=True)
                try:
                    自身.工作线程.start()
                except Exception as 错误:
                    自身.工作线程=None
                    if 自身.是当前根智能体():
                        自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」没能启动运行: {错误}')
                    return
        自身.有提醒要看.set()

    def 拆除(自身)->None:
        '停掉计时器，叫醒线程，等它和空闲等待退出'
        with 自身.拆除锁:
            if 自身.正在拆:
                return
            自身.正在拆=True
        with 自身.线程锁:
            自身.停止中=True
            自身.已请求=False
            工作线程=自身.工作线程
        自身.取消时器()
        自身.停止事件.set()
        自身.有提醒要看.set()
        要等=[]
        if 工作线程 is not None:
            要等.append(工作线程)
        if 自身.空闲线程 is not None:
            要等.append(自身.空闲线程)
        for 线程 in 要等:
            线程.join(timeout=30)
            if 线程.is_alive():
                自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」的线程在 30 秒内没有退出')

    def 工作循环(自身)->None:
        '睡着，直到有提醒要看。坏了或拆掉才离开'
        try:
            while True:
                自身.有提醒要看.wait()
                自身.有提醒要看.clear()
                if 自身.停止中 or 自身.已坏:
                    return
                if not 自身.已请求:
                    continue
                try:
                    自身.上下文.agents.无发起方(自身.做完排队的查看)
                except Exception as 错误:
                    if 自身.是当前根智能体():
                        自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」运行失败: {错误}')
                    自身.已坏=True
                    return
        finally:
            with 自身.线程锁:
                if 自身.工作线程 is threading.current_thread():
                    自身.工作线程=None

    def 做完排队的查看(自身)->None:
        '同一条线程里把积压的请求看完'
        while 自身.已请求 and (not 自身.停止中) and (not 自身.已坏):
            自身.已请求=False
            自身.看一遍提醒()

    def 是当前根智能体(自身)->bool:
        '注册表里仍是这一个，并且仍是根'
        标识=自身.智能体.id
        return 自身.上下文.agents.获取(标识) is 自身.智能体 and 自身.智能体 in 自身.上下文.agents.诸根()

    def 现在还能发提醒(自身)->bool:
        '没在拆，并且还是当前根'
        return (not 自身.停止中) and 自身.是当前根智能体()

    def 取消时器(自身)->None:
        '有计时器就取消'
        if 自身.计时器 is None:
            return
        取消=自身.计时器[0]
        自身.计时器=None
        if 取消 is not None:
            取消()

    def 设定时器(自身,目标:int,现在:int)->None:
        '最长等一天。醒来再对一次现在的时间'
        延迟毫秒=min(目标-现在,最长等待毫秒)
        if 延迟毫秒<=0:
            延迟毫秒=1#排期不接受非正延迟，已到期改为尽快
        槽=[None]#计时器槽；自身.计时器按身份共享这个单元，不能换成 nonlocal
        def 到期()->None:
            if 自身.计时器 is not 槽:
                return
            自身.计时器=None
            自身.请求看一遍提醒()
        自身.计时器=槽
        取消=排期(延迟毫秒,到期)
        if 自身.计时器 is 槽:
            槽[0]=取消
        else:
            取消()

    def 等待空闲(自身)->None:
        '这一轮没轮到空闲。另开一条线程等，等到了再看'
        if 自身.空闲线程 is not None:
            return
        def 干活()->None:
            try:
                while not 自身.停止事件.is_set():
                    try:
                        自身.智能体.等到空闲()
                        break
                    except Exception as 错误:
                        if 自身.是当前根智能体():
                            自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」等待空闲失败: {错误}')
                        break
            finally:
                自身.空闲线程=None
                自身.请求看一遍提醒()
        线程=threading.Thread(target=干活,daemon=True)
        自身.空闲线程=线程
        线程.start()

    def 看一遍提醒(自身)->None:
        '先确认日志已保存，再决定发一条、发一批，或等到下一个时刻'
        #先停旧计时器，并确认这份日志已经落盘
        自身.取消时器()
        if not 自身.现在还能发提醒():
            return
        try:
            确认已经保存(自身.上下文,自身.智能体.session)
        except Exception as 错误:
            if 自身.是当前根智能体():
                自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」持久预检失败: {错误}')
            return
        if not 自身.现在还能发提醒():
            return

        #重放后决定发一条、发一批，或等到下一次
        try:
            当前=重放成还有效的提醒(自身.智能体.session.ownEvents())
        except Exception as 错误:
            自身.已坏=True
            自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」的日程日志损坏: {错误}')
            return
        现在=当前毫秒()
        try:
            决定=选出该发的提醒(当前,现在)
        except Exception as 错误:
            自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」决定下一次提醒失败: {错误}')
            return
        if isinstance(决定,等待决定):
            if 决定.下次毫秒 is not None:
                自身.设定时器(决定.下次毫秒,现在)
            return
        def 空闲时发送(_维护通道)->bool:
            #发送前再读一遍；没到期就只重设计时器
            if not 自身.现在还能发提醒():
                return False
            try:
                再读=重放成还有效的提醒(自身.智能体.session.ownEvents())
            except Exception as 错误:
                自身.已坏=True
                自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」的日程日志损坏: {错误}')
                return False
            发送时=当前毫秒()
            try:
                此刻=选出该发的提醒(再读,发送时)
            except Exception as 错误:
                自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」决定下一次提醒失败: {错误}')
                return False
            if isinstance(此刻,等待决定):
                if 此刻.下次毫秒 is not None:
                    自身.设定时器(此刻.下次毫秒,发送时)
                return False

            #拼好文本再投递，然后把派发写进会话
            try:
                if isinstance(此刻,一次性决定):
                    文本=拼成提醒文本(此刻.记录)
                else:
                    文本=拼成固定频率提醒文本(此刻.批次)
                自身.智能体.后续(提醒消息(文本))
            except Exception as 错误:
                if 自身.是当前根智能体():
                    自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」拼提醒或投递失败: {错误}')
                return False
            try:
                会话=自身.智能体.session
                if isinstance(此刻,一次性决定):
                    会话.追加('schedule/change',派发变更(此刻.记录.标识).组字典())
                else:
                    for 提醒 in 此刻.批次:
                        会话.追加('schedule/change',派发变更(提醒.记录.标识,此刻.接受时间).组字典())
            except Exception as 错误:
                自身.已坏=True
                自身.取消时器()
                自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」写入派发记录失败: {错误}')
                return False
            return True

        #维护通道发出去之后再确认落盘，还能发就再看一遍
        try:
            发出了=自身.智能体.执行维护(空闲时发送)
        except Exception:
            if 自身.是当前根智能体():
                自身.等待空闲()
            return
        if not 发出了:
            return
        try:
            确认已经保存(自身.上下文,自身.智能体.session)
        except Exception as 错误:
            if 自身.是当前根智能体():
                自身.上下文.日志.警告(f'日程: 智能体「{自身.智能体.id}」派发后的持久确认失败: {错误}')
            return
        if 自身.现在还能发提醒():
            自身.请求看一遍提醒()
