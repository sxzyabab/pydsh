'宿主内存里的会话阅读记录，服务名仍叫 sessionStatus'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.cordis import 服务
from .异常 import 会话状态不可用错误,会话状态未找到错误
from .跟随 import 阅读跟随者
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话

__all__=['会话状态服务','空记录']

def 空记录()->dict:
    '一份还没有任何回合结束的阅读记录'
    return {'completedTurn':0,'failed':False,'readTurn':0,'manualUnread':False}

def 信号已取消(信号:object|None)->bool:
    '网关若传入带 aborted 的信号，开口前就停。同进程不传信号'
    if 信号 is None:
        return False
    return getattr(信号,'aborted',False) is True

class 会话状态服务(服务):
    '同一宿主上各界面共享的阅读记录。标记阅读不会改模型历史'
    依赖=['sessions','sessionPersistence']
    def __init__(自身,上下文:上下文):
        '以 sessionStatus 登记'
        super().__init__(上下文,'sessionStatus')
        自身.记录={}
        自身.关闭中=False
        自身.跟随者=set()

    def 初始化(自身):
        '卸下时关掉跟随并丢掉记录。只把本服务运行期间结束的回合记成未读'
        def 登记关闭()->可调用:
            '纤程结束时清场'
            def 清理():
                '关闭跟随并清空记录'
                自身.关闭中=True
                for 跟随者 in list(自身.跟随者):
                    跟随者.关闭()
                自身.跟随者.clear()
                自身.记录.clear()
            return 清理
        自身.ctx.副作用(登记关闭,'session-status: close followers and discard records')
        def 会话事件(派发对象:object,会话:会话,事件:object):
            '服务起来之前的历史不算未读。从日志重放的 turn/end 到不了这个监听'
            if 事件['type']!='turn/end':
                return
            数据=事件['data']
            自身.完成(会话.id,数据['turn'],数据['reason']['kind']=='error')
        自身.ctx.监听('session/event',会话事件)

    def 断言开着(自身):
        '正在关闭就拒绝新的标记和跟随'
        if 自身.关闭中:
            raise 自身.不可用(RuntimeError('会话状态服务正在关闭'))

    def 允许(自身,会话标识:str)->bool:
        '当前调用方能不能看见这个会话的阅读记录'
        #单树里同进程即所有者，访问源恒为空
        return True

    def 视图(自身,会话标识:str,记录:dict)->dict:
        '补上会话标识，交给跟随方'
        return {
            'sessionId':会话标识,
            'completedTurn':记录['completedTurn'],
            'failed':记录['failed'],
            'readTurn':记录['readTurn'],
            'manualUnread':记录['manualUnread'],
        }

    def 发布(自身,会话标识:str,记录:dict):
        '把整份记录的替换交给每一代跟随'
        帧={'type':'changed','state':自身.视图(会话标识,记录)}
        for 跟随者 in list(自身.跟随者):
            跟随者.推入(帧)

    def 完成(自身,会话标识:str,回合:int,失败:bool):
        '记下这一次结束的回合，以及它是不是执行错误'
        原先=自身.记录[会话标识] if 会话标识 in 自身.记录 else 空记录()
        下一=dict(原先)
        下一['completedTurn']=回合
        下一['failed']=失败
        自身.记录[会话标识]=下一
        自身.发布(会话标识,下一)

    def 不可用(自身,原因:object)->会话状态不可用错误:
        '暂时写不进去。原先的记录还留着'
        return 会话状态不可用错误(
            '阅读状态没能更新。请再试一次。如果同步不可用，重新加载页面。',
            {},
            原因,
        )

    def 停止跟随(自身):
        '叫醒同进程里堵在 follow 上的阅读线程'
        for 跟随者 in list(自身.跟随者):
            跟随者.关闭()

    def mark(自身,会话标识:str,动作:dict):
        '显式未读替换手动标记。确认和已读只把已读回合往前推'
        自身.断言开着()
        if 自身.ctx.sessions.获取(会话标识) is None:
            try:
                存在=自身.ctx.sessionPersistence.观察(会话标识) is not None
            except Exception as 原因:
                raise 自身.不可用(原因)
            自身.断言开着()
            if 存在 is not True:
                raise 会话状态未找到错误('会话已经不存在',{'sessionId':会话标识})
        记录=自身.记录[会话标识] if 会话标识 in 自身.记录 else 空记录()
        if 动作['type']=='acknowledge':
            手动=记录['manualUnread']
        else:
            手动=动作['type']=='unread'
        if 动作['type']=='unread':
            已读回合=记录['readTurn']
        else:
            已读回合=max(记录['readTurn'],min(动作['throughTurn'],记录['completedTurn']))
        下一={
            'completedTurn':记录['completedTurn'],
            'failed':记录['failed'],
            'manualUnread':手动,
            'readTurn':已读回合,
        }
        自身.记录[会话标识]=下一
        自身.发布(会话标识,下一)

    def follow(自身,信号:object|None=None):
        '先给允许看见的基线，再给整份记录的替换。同进程不靠已删除的连接'
        自身.断言开着()
        if 信号已取消(信号):
            raise 自身.不可用(RuntimeError('阅读跟随已经取消'))
        跟随者=阅读跟随者()
        自身.跟随者.add(跟随者)
        try:
            项=[]
            for 会话标识,记录 in 自身.记录.items():
                if 自身.允许(会话标识):
                    项.append(自身.视图(会话标识,记录))
            yield {'type':'baseline','items':项}
            for 帧 in 跟随者.读取():
                if 自身.允许(帧['state']['sessionId']):
                    yield 帧
        finally:
            自身.跟随者.discard(跟随者)
            跟随者.关闭()
