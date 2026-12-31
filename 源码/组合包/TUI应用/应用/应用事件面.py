'TUI 应用的事件面：订阅、主循环、队列抽取与阻塞项同步'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import time
from traceback import format_exc as 取栈文本
from ..模型.状态推导 import 状态推导
from .应用常量 import 轮询秒, 响铃间隔, 最大重绘间隔
from .审批 import 审批浮层
from .提问 import 提问浮层
if 仅类型检查:
    from 依赖.cordis import 上下文
    from 内核.会话 import 会话,会话事件
    from ..模型.对话视图 import 对话视图

__all__=['应用事件面']

class 应用事件面:
    '订阅、主循环与队列处理'

    def 订阅(自身,上下文:上下文):
        '挂会话事件、助手流、审批瀑布与工作区变更'

        def 收事件(派发对象:object,会话:会话,事件:会话事件):
            '只收本进程有视图的会话，标题事件例外'
            号=getattr(会话,'id',None)
            if 号 is None:
                return
            if 号 not in 自身.视图表 and 事件.类型!='session/title':
                return
            自身.队列.append(('事件',号,事件))

        def 收帧(派发对象:object,载荷:dict):
            '助手流帧只收有视图的会话'
            会话号=getattr(getattr(载荷.get('agent'),'session',None),'id',None)
            if 会话号 in 自身.视图表:
                自身.队列.append(('帧',会话号,载荷['frame']))

        def 收审批(派发对象:object,请求:dict,下一步:可调用)->object:
            '别的会话交给下一步，本会话先登记'
            if 请求['agent'].session.id not in 自身.视图表:
                return 下一步()
            return 自身.审批台.登记(请求)

        def 列表变(*_位置参数:object):
            '工作区变更让左栏下一帧重读'
            自身._上次会话刷新=0.0

        自身.退订.append(上下文.监听('session/event',收事件))
        自身.退订.append(上下文.监听('agent/assistant-stream',收帧))
        自身.退订.append(上下文.监听('approval/request',收审批))
        自身.退订.append(上下文.监听('workspaces/changed',列表变))

    def 退订全部(自身):
        '退出时摘掉全部监听'
        for 停 in 自身.退订:
            停()
        自身.退订=[]

    def 跑(自身,上下文:上下文):
        '进备用屏跑主循环，退出时恢复终端'
        自身.终端.探测()
        自身.终端.进入()
        自身.终端.设标题('pydsh')
        try:
            自身.订阅(上下文)
            自身._回灌(自身.活动)
            try:
                while not 自身.要退出:
                    自身._抽队列()
                    自身._同步阻塞项()
                    现在=time.monotonic()
                    if 自身.脏 or 现在-自身._上次画>=最大重绘间隔:
                        自身._画()
                        自身.脏=False
                        自身._上次画=现在
                    键=自身.终端.读键(轮询秒)
                    if 键 is not None:
                        自身.派按键(键)
            except BaseException:
                #备用屏一退屏幕上就只剩退出后那几行，完整栈要在这里先留下
                自身.记故障(取栈文本())
                raise
        finally:
            自身.退订全部()
            自身.收件箱.全部放()
            自身.终端.退出()

    def _回灌(自身,视图:对话视图):
        '从会话日志折最近若干轮'
        会话=视图.智能体.session
        视图.转录.回灌(会话.snapshotEvents(0,会话.seq))
        视图.表.清理(视图.转录.块列表)
        视图.状态=状态推导()
        现在=time.monotonic()
        for 事件 in 视图.转录.事件列表:
            视图.状态.收事件(事件,现在)
        if 视图.状态.状态.阶段=='完成未读':
            视图.状态.已读()
        视图.上次总高=视图.表.总高(视图.转录.块列表)
        for 事件 in reversed(视图.转录.事件列表):
            if 事件.类型!='session/title':
                continue
            标题=(事件.数据 or {}).get('title')
            if 标题:
                视图.标题=str(标题)
                自身._标题缓存[会话.id]=str(标题)
            break

    def _抽队列(自身):
        '把排队的会话事件与流帧折进各自的转录'
        现在=time.monotonic()
        while len(自身.队列)>0:
            种类,号,载荷=自身.队列.popleft()
            新标题=None
            if 种类=='事件' and 载荷.类型=='session/title':
                新标题=(载荷.数据 or {}).get('title')
                if 新标题:
                    自身._标题缓存[号]=str(新标题)
                    自身._上次会话刷新=0.0
            elif 种类=='事件' and 载荷.类型=='user/message':
                自身._上次会话刷新=0.0
            视图=自身.视图表.get(号)
            if 视图 is None:
                continue
            if 种类=='事件':
                视图.转录.收会话事件(载荷)
                视图.状态.收事件(载荷,现在)
                if 新标题:
                    视图.标题=str(新标题)
            else:
                视图.转录.收流帧(载荷)
                视图.状态.收流帧(载荷,现在)
            自身.脏=True
        for 视图 in 自身.视图表.values():
            总=视图.表.总高(视图.转录.块列表)
            if 总!=视图.上次总高:
                if not 视图.视口.贴底:
                    视图.视口.标记新增(总-视图.上次总高)
                视图.上次总高=总

    def _同步阻塞项(自身):
        '有审批或提问在等人就开浮层，并在到点时补一次响铃'
        自身.浮层.列表=[层 for 层 in 自身.浮层.列表
            if not (isinstance(层,(审批浮层,提问浮层)) and 层.项.已解决)]
        待批,待答=自身.收件箱.计数()
        自身.活动.状态.设待决(待批,待答,自身.活动.智能体.状态=='running',time.monotonic())
        待=自身.收件箱.阻塞待决()
        if len(待)==0:
            自身.收件箱.清理()
            自身.已弹过=set()
            自身.响铃表={}
            return
        项=待[0]
        if 项.序号 not in 自身.已弹过:
            自身.已弹过.add(项.序号)
            自身.收件箱.上前台(项.序号)
            自身.响铃表[项.序号]=time.monotonic()
            自身.终端.响铃()
            自身.浮层.推入(审批浮层(项,自身.收件箱) if 项.种类=='审批'
                else 提问浮层(项,自身.收件箱))
            自身.脏=True
            return
        if time.monotonic()-自身.响铃表.get(项.序号,0.0)>=响铃间隔:
            自身.响铃表[项.序号]=time.monotonic()
            自身.终端.响铃()
