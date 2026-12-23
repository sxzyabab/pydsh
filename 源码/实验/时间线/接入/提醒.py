'主智能体太久没更新任务时提醒。P0 变更先合并再送一条通知'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json
from ....工具.线程调度 import 线程调度器
from ....模型后端.llm import 消息工具
from ..协作.委派 import 委派工具
from ..策略.策略 import 语言文本,策略工具
from ..任务.优先级 import 任务优先级工具
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.工具 import 工具执行
    from ....内核.会话 import 会话
    from ....内核.作用域 import 作用域载体
    from ..策略.配置 import 实时配置
    from ..存储.存储 import 时间线存储

__all__=['提醒工具']

合并毫秒=750


class 提醒工具:
    '任务维护提醒与 P0 优先级通知的合并调度'
    @staticmethod
    def 安装(上下文:上下文,配置:实时配置,存储:时间线存储,拥有:可调用):
        '数的是主智能体的步，不是工具调用，也不是独立的报告请求'
        活动={}
        紧急={}
        盒子={'已卸':False}

        def 优先级(会话:会话):
            '运行中的管理者才收 P0 通知。短时间里的多次修改合成一条'
            if 盒子['已卸']:
                return
            for 智能体 in 上下文.agents.列出():
                if 委派工具.是工作者(智能体) or 智能体.session.id!=会话.id:
                    continue
                if 智能体.状态!='running' or not 拥有(智能体):
                    continue
                if 智能体 not in 紧急:
                    紧急[智能体]={'取消':None,'待定':None}
                状态=紧急[智能体]
                if 状态['取消'] is not None:
                    状态['取消']()
                状态['取消']=提醒工具.稍后(上下文,配置,存储,智能体,状态,盒子)

        上下文.监听('timeline/priority',优先级)

        def 维护文本(组装:object)->str:
            '到了步数才插入一句检查点提醒'
            智能体=组装.get('agent') if isinstance(组装,dict) else None
            if 智能体 is None or 委派工具.是工作者(智能体) or not 存储.可用(智能体.session):
                return ''
            状态=活动.get(智能体)
            if 状态 is None or 状态['stale']<配置.提醒步数:
                return ''
            return (
                'Task progress checkpoint: Save changes to the current goal’s tree, '
                'or start one if this multi-step goal has none. Use timeline_pull '
                'when choosing the next task.'
            )

        上下文.systemPrompt.上下文({
            'name':'timeline:maintenance',
            'order':121,
            'required':True,
            'interpolate':False,
            'text':维护文本,
        })

        def 请求(派发对象:作用域载体,载荷:dict,下一步:可调用)->object:
            '这一步的配置先交给后面的监听器，再给非工作者记一步'
            配置结果=下一步()
            if 盒子['已卸'] or 委派工具.是工作者(载荷['agent']) or not 拥有(载荷['agent']):
                return 配置结果
            智能体=载荷['agent']
            状态=活动.get(智能体)
            if 状态 is None or 状态['turn']!=载荷['turn']:
                状态={'turn':载荷['turn'],'step':-1,'stale':0}
                活动[智能体]=状态
            if 状态['step']==载荷['step']:
                return 配置结果
            状态['step']=载荷['step']
            状态['stale']+=1
            return 配置结果

        上下文.监听('agent/request',请求,{'全局':True})

        def 工具结果(派发对象:作用域载体,执行:工具执行,结果:object):
            '成功的 timeline_tasks 把陈旧计数清零'
            if 执行.智能体 is None:
                return
            状态=活动.get(执行.智能体)
            if 执行.工具名=='timeline_tasks' and not 提醒工具.是错误(结果) and 状态 is not None:
                状态['stale']=0

        上下文.监听('tools/result',工具结果,{'全局':True})

        def 已拆除(派发对象:作用域载体,载荷:dict):
            '智能体走了就停掉还没发出的通知'
            智能体=载荷['agent']
            活动.pop(智能体,None)
            状态=紧急.pop(智能体,None)
            if 状态 is not None and 状态['取消'] is not None:
                状态['取消']()

        上下文.监听('agent/disposed',已拆除,{'全局':True})

        def 清掉()->可调用:
            '卸下时取消定时，并拿掉还在收件箱里的通知'
            def 拆除():
                '标记卸下'
                盒子['已卸']=True
                for 智能体,状态 in list(紧急.items()):
                    if 状态['取消'] is not None:
                        状态['取消']()
                    if 状态['待定'] is not None:
                        智能体.inbox.移除(状态['待定'])
                紧急.clear()
                活动.clear()
            return 拆除

        上下文.副作用(清掉,'timeline: task maintenance reminders')

    @staticmethod
    def 稍后(上下文:上下文,配置:实时配置,存储:时间线存储,智能体:object,状态:dict,盒子:dict)->可调用:
        '合并窗口结束再注入。注入失败只记日志'
        def 发出():
            '智能体已经不在跑就放弃这一条'
            状态['取消']=None
            if 盒子['已卸'] or 智能体.状态!='running':
                return
            try:
                if 状态['待定'] is not None:
                    智能体.inbox.移除(状态['待定'])
                状态['待定']=None
                摘要=语言文本[策略工具.输出语言(配置.语言,配置.界面语言)]['priority']
                消息=消息工具.创建用户消息({
                    'source':{
                        'kind':'timeline-priority',
                        'form':'notice',
                        'summary':摘要,
                    },
                    'content':[{
                        'type':'text',
                        'text':(
                            'Timeline priority update: P0 changed. At the next safe '
                            'checkpoint, prefer the highest-priority eligible work '
                            'within the current goal.\nEligible prioritized tasks: '
                            +json.dumps(任务优先级工具.优先任务(存储.状态于(智能体.session)['view']['trees']),ensure_ascii=False)
                        ),
                    }],
                })
                智能体.注入(消息)
                状态['待定']=消息['id']
            except Exception as 错误:
                上下文.日志.警告('时间线优先级通知失败：'+str(错误))

        return 线程调度器.排期(合并毫秒,发出)

    @staticmethod
    def 是错误(结果:object)->bool:
        '工具结果上的 isError 为真才算失败'
        if isinstance(结果,dict):
            return 结果.get('isError') is True
        return getattr(结果,'isError',False) is True
