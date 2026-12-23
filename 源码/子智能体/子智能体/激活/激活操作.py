'激活对象的只读入口、并发原语与结果捕获'
from __future__ import annotations
from collections.abc import Callable as 可调用
import threading#把同一子的操作排成一队
from .助手输出 import 最终助手输出
from .生命周期 import 生命周期工具
from ..异常 import 子智能体不可续跑,子智能体数量已满
from ..类型.类型 import 子智能体结果
from .管理器数据 import 驻留激活

__all__=[
    '激活池','子体锁','激活工具',
]

class 激活工具:
    '围绕一条驻留激活的只读判断与结果捕获'
    @staticmethod
    def 激活智能体(激活:驻留激活)->object|None:
        '读本地执行保留的活智能体；外部跑没有'
        if 激活.种类=='local':
            return 激活.句柄.智能体
        return None

    @staticmethod
    def 要求本地激活(激活:驻留激活)->驻留激活:
        '接受后续输入前要求本地驻留'
        if 激活.种类=='local':
            return 激活
        raise 子智能体不可续跑('子智能体 "'+str(激活.子标识)+'" 不接受后续输入')

    @staticmethod
    def 观察本地失败(激活:驻留激活,唤醒:可调用):
        '保留没有更晚已提交回合结束盖过的本地失败'
        孩子=激活.句柄.智能体
        def 智能体错误到达(派发对象:object,载荷:object):
            'agent/error：第一参是作用域载体。记下当前序号并唤醒'
            智能体=载荷['agent'] if isinstance(载荷,dict) and 'agent' in 载荷 else None
            if 智能体 is not 孩子:
                return
            激活.失败于=孩子.session.seq
            唤醒()
        def 会话事件到达(派发对象:object,会话:object,事件:object=None):
            '更晚的 turn/end 清掉失败标记'
            if 事件 is None and isinstance(会话,tuple):#监听器有时把会话和事件合成一个元组
                会话,事件=会话
            if 会话 is not 孩子.session:
                return
            if 事件 is None or 事件.类型!='turn/end':
                return
            失败于=激活.失败于
            if 失败于 is not None and 事件.序号>=失败于:
                激活.失败于=None
        孩子.ctx.监听('agent/error',智能体错误到达)
        孩子.ctx.监听('session/event',会话事件到达)

    @staticmethod
    def 捕获本地结果(激活:驻留激活)->子智能体结果:
        '捕获本地输出，并保留没有更晚已提交回合结束的失败。结果是跨包载荷，保持字典'
        事件列表=激活.句柄.智能体.session.snapshotEvents(激活.输出起点)
        输出=最终助手输出(事件列表)
        if 输出 is None:
            输出=[]
        停止原因='error' if 激活.失败于 is not None else 生命周期工具.纪元停止原因(事件列表)#失败优先于纪元停止原因
        结构化=激活.结构化
        if 结构化 is not None:
            捕获的值=结构化.读取捕获()
            if 捕获的值 is not None:
                return 子智能体结果(tuple(输出),停止原因,捕获的值.内容)
            if 停止原因=='completed':
                return 子智能体结果(tuple(输出),'error')
        return 子智能体结果(tuple(输出),停止原因)

class 激活池:
    '经不间断可续运行父链共享的进程内槽位'
    def __init__(自身):
        '建立空槽位集'
        自身._槽位=set()

    def 预留(自身,容量:int)->可调用:
        '重建前预留；释放对未发布回滚也幂等。返回幂等释放器'
        if len(自身._槽位)>=容量:
            raise 子智能体数量已满(
                '已达到子智能体上限（活动子体上限：'+str(容量)+'）；请等现有子体结束，'
                +'或用当前智能体完成这项工作',
            )
        槽=object()
        自身._槽位.add(槽)
        def 释放():
            '归还槽位'
            自身._槽位.discard(槽)
        return 释放

class 子体锁:
    '把同一耐久子体的投递、释放与拆除串行化'
    def __init__(自身):
        '每个子一把锁，后一次等前一次做完'
        自身._门={}#子 id 到锁
        自身._闸=threading.Lock()#保护门表

    def 运行(自身,子标识:str,操作:可调用)->object:
        '排在这个子之前的操作后面。在调用线程执行并返回操作结果'
        with 自身._闸:
            门=自身._门.get(子标识)
            if 门 is None:
                门=threading.Lock()
                自身._门[子标识]=门
        with 门:#前一次结束后才执行，失败不传染给下一次
            return 操作()
