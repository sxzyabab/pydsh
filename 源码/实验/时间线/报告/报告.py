'会话还在跑的时候按经过时间出报告。停用后不再发新请求，进行中的请求在下一块停下'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.线程调度 import 线程调度器
lazy from ....基础设施.通用工具 import 当前毫秒
lazy from ..策略.策略 import 分钟毫秒
lazy from ..策略.周期 import 报告节奏
lazy from ..协作.委派 import 委派工具
lazy from .生成 import 报告生成工具
lazy from .窗口 import 报告窗口工具
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话,会话事件
    from ....内核.作用域 import 作用域载体
    from ..策略.配置 import 实时配置
    from ..存储.存储 import 时间线存储

__all__=['报告安装工具']


class 报告安装工具:
    '把报告调度挂到智能体、会话事件和易变配置监听上'
    @staticmethod
    def 安装(上下文:上下文,配置:实时配置,存储:时间线存储,拥有:可调用,槽位:object):
        '空闲会话等到下一轮再补。同一时刻的报告份数受 maxConcurrent 限制'
        工作={}
        盒子={'启用':配置.报告启用,'已停':False,'活动数':0}

        def 状态于(入口:dict)->dict:
            '这一会话当前的投影'
            return 存储.状态于(入口['agent'].session)

        def 暂停(入口:dict):
            '取消这一会话的分钟定时'
            if 入口['取消'] is not None:
                入口['取消']()
                入口['取消']=None

        def 武装(入口:dict):
            '只有正在跑、且没有进行中的报告时才挂下一分钟'
            if 盒子['已停'] or not 盒子['启用']:
                return
            if 工作.get(入口['agent'].session.id) is not 入口:
                return
            if 入口['agent'].状态!='running' or not 拥有(入口['agent']):
                return
            if not 存储.可用(入口['agent'].session):
                return
            if 入口['取消'] is not None or 入口['进行中']:
                return

            def 到点(入口:dict=入口):
                '这一分钟到了就再看有没有到期的报告。定时器回调里不能再持有已取消的那次'
                入口['取消']=None
                泵()

            入口['取消']=线程调度器.排期(分钟毫秒,到点)

        def 附着(智能体:object):
            '子会话和没有存储的会话不排报告'
            if 智能体.session.id in 工作:
                return
            if not 存储.可用(智能体.session):
                return
            if 委派工具.是工作者(智能体) or not 拥有(智能体):
                return
            状态=存储.状态于(智能体.session)
            入口={
                'agent':智能体,
                '取消':None,
                '重试':{},
                '快照':None,
                '快照当前':False,
                '汇总快照':None,
                '已覆盖':状态['covered'],
                '上次结束':状态['lastReportEnd'],
                '进行中':False,
                '停止':False,
                '等待流':False,
                'slot':槽位,
            }
            工作[智能体.session.id]=入口
            武装(入口)

        def 泵():
            '有空位就挑到期的会话。刚开始的排到后面'
            if 盒子['已停'] or not 盒子['启用'] or 盒子['活动数']>=配置.并发上限:
                return
            节奏=报告节奏(配置.间隔毫秒,tuple(配置.汇总因子))
            策略=节奏.策略文本()
            周期表=节奏.周期表()
            for 入口 in list(工作.values()):
                if 入口['进行中'] or 入口['agent'].状态!='running':
                    continue
                if not 拥有(入口['agent']) or not 存储.可用(入口['agent'].session):
                    continue
                现在=当前毫秒()
                基底到期=报告窗口工具.基底到期(入口,现在,节奏.间隔毫秒,状态于) and 报告窗口工具.基底结束(入口,现在,状态于) is not None
                汇总到期=报告窗口工具.有汇总(入口,周期表,策略,现在,状态于)
                if not 报告窗口工具.可以(入口,-1,现在) or not ((报告窗口工具.可以(入口,0,现在) and 基底到期) or 汇总到期):
                    武装(入口)
                    continue
                if 盒子['活动数']>=配置.并发上限:
                    break
                工作.pop(入口['agent'].session.id,None)
                工作[入口['agent'].session.id]=入口
                暂停(入口)
                盒子['活动数']+=1
                入口['进行中']=True
                入口['停止']=False
                线程调度器.启动线程('D2',报告生成工具.运行(入口,上下文,配置,存储,状态于,盒子,武装,泵),'timeline-report')
                武装(入口)

        def 创建(派发对象:作用域载体,载荷:dict):
            '新的管理者会话开始排程。第一参是作用域载体'
            附着(载荷['agent'])

        def 状态变化(派发对象:作用域载体,载荷:dict):
            '空闲停表，运行起来再排。第一参是作用域载体'
            附着(载荷['agent'])
            入口=工作.get(载荷['agent'].session.id)
            if 入口 is None:
                return
            if 载荷['status']=='idle':
                暂停(入口)
            else:
                武装(入口)
                泵()

        def 已拆除(派发对象:作用域载体,载荷:dict):
            '会话走了就停掉它的请求。第一参是作用域载体'
            入口=工作.pop(载荷['agent'].session.id,None)
            if 入口 is None:
                return
            暂停(入口)
            入口['停止']=True

        def 会话事件(派发对象:作用域载体,会话:会话,事件:会话事件):
            '轮次结束丢掉主上下文快照。表面操作让快照不再算当前'
            入口=工作.get(会话.id)
            if 入口 is None:
                return
            if 事件.表面操作 is not None:
                入口['快照当前']=False
            if 事件.类型=='turn/end':
                入口['快照']=None
                入口['等待流']=False
            if 事件.类型=='turn/start':
                泵()

        def 请求(派发对象:作用域载体,载荷:dict,下一步:可调用)->object:
            '这次模型请求之后的无目的流才算主上下文'
            入口=工作.get(载荷['agent'].session.id)
            if 入口 is not None:
                入口['等待流']=True
            return 下一步()

        def 流(派发对象:object,选项:object,下一步:可调用)->object:
            '主请求没有 purpose。报告自己的 purpose 排除在外'
            if 盒子['启用'] and isinstance(选项,dict) and 选项.get('sessionId') is not None and 选项.get('purpose') is None:
                入口=工作.get(选项['sessionId'])
                if 入口 is not None and 入口['等待流'] and 入口['agent'].状态=='running':
                    报告窗口工具.记下快照(入口,选项,状态于)
                    入口['等待流']=False
                    泵()
            return 下一步()

        def 易变(*_位置参数:object):
            '关掉报告时清掉快照并让进行中的请求在下一块停下'
            if 盒子['启用']==配置.报告启用:
                return
            盒子['启用']=配置.报告启用
            if 盒子['启用']:
                泵()
                return
            for 入口 in 工作.values():
                暂停(入口)
                入口['快照']=None
                入口['汇总快照']=None
                入口['重试'].clear()
                入口['停止']=True

        上下文.监听('loader/volatile-update',易变)
        上下文.监听('agent/created',创建,{'全局':True})
        上下文.监听('agent/status',状态变化,{'全局':True})
        上下文.监听('agent/disposed',已拆除,{'全局':True})
        上下文.监听('session/event',会话事件,{'全局':True})
        上下文.监听('agent/request',请求,{'全局':True})
        上下文.监听('llm/stream',流,{'全局':True,'前置':True})

        def 清掉()->可调用:
            '卸下时停表并让进行中的报告退出'
            def 拆除():
                '标记停止'
                盒子['已停']=True
                for 入口 in list(工作.values()):
                    暂停(入口)
                    入口['停止']=True
                工作.clear()
            return 拆除

        上下文.副作用(清掉,'timeline: timers and requests')
        for 智能体 in 上下文.agents.列出():
            if not 委派工具.是工作者(智能体):
                附着(智能体)
