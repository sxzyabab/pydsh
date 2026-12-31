'会话还在跑的时候按经过时间出报告。停用后不再发新请求，进行中的请求在下一块停下'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....基础设施.通用工具 import 当前毫秒
lazy from ..异常 import 时间线错误
lazy from ..策略.策略 import 分钟毫秒,语言文本,策略工具
lazy from ..策略.周期 import 周期工具
lazy from ..记录.记录 import 记录工具
lazy from ..记录.校验任务 import 任务校验工具
lazy from .摘要 import 报告摘要工具
lazy from .窗口 import (
    报告设置,报告窗口工具,
)
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..策略.配置 import 实时配置
    from ..存储.存储 import 时间线存储

__all__=['停止错误','报告生成工具']


class 停止错误(时间线错误):
    '报告被关掉或插件卸下。不当成需要一分钟后重试的失败'
    def __init__(自身):
        '没有额外说明'
        super().__init__('时间线区间报告已停止')


class 报告生成工具:
    '一次报告生成从检查、保存到失败通知的流程'
    @staticmethod
    def 运行(入口:dict,上下文:上下文,配置:实时配置,存储:时间线存储,状态于:可调用,盒子:dict,武装:可调用,泵:可调用)->可调用:
        '丢到 D2。返回的函数才是线程目标'
        def 目标():
            '跑完这一次之后把空位让出来'
            try:
                报告生成工具.检查(入口,上下文,配置,存储,状态于,盒子)
            except Exception as 错误:
                上下文.日志.警告('时间线报告失败：'+str(错误))
            finally:
                if 入口['取消'] is not None:
                    入口['取消']()
                    入口['取消']=None
                入口['进行中']=False
                盒子['活动数']-=1
                if not 盒子['已停']:
                    武装(入口)
                    泵()
        return 目标

    @staticmethod
    def 检查(入口:dict,上下文:上下文,配置:实时配置,存储:时间线存储,状态于:可调用,盒子:dict):
        '一次操作锁住当时的周期和提示，包括它产出的汇总'
        标识=任务校验工具.校验报告标识(记录工具.新建标识('report'))
        失败=None
        try:
            if 状态于(入口)['lastReportEnd']>入口['上次结束']:
                报告窗口工具.刷盘(入口,上下文,状态于)
            设置=报告设置.从配置(配置)
            策略=设置.节奏.策略文本()
            快照=入口['快照']
            计数=状态于(入口)['toolCount'] if 快照 is None else 快照['toolCount']
            现在=当前毫秒()
            结束=None
            if 报告窗口工具.可以(入口,0,现在) and 报告窗口工具.基底到期(入口,现在,设置.节奏.间隔毫秒,状态于):
                结束=报告窗口工具.基底结束(入口,现在,状态于)
            状态=状态于(入口)
            起点=报告窗口工具.基底起点(入口,状态,现在)
            区间=周期工具.活动区间(状态['activity'],起点,现在 if 结束 is None else 结束)
            工作毫秒=0
            for 从,到 in 区间:
                工作毫秒+=到-从
            if 起点==入口['上次结束']:
                工作毫秒+=状态['activity']['olderWorkMs']
            无活动=语言文本[策略工具.输出语言(设置.语言,设置.界面语言)]['noActivity']
            草稿={
                'id':标识,
                'level':0,
                'start':起点,
                'end':现在 if 结束 is None else 结束,
                'policy':策略,
                'children':[],
                'source':'no-activity' if 计数==入口['已覆盖'] else 'model',
                'toolCount':max(0,计数-入口['已覆盖']),
                'covered':计数,
                'contextSeq':0 if 快照 is None else 快照['seq'],
                'workMs':工作毫秒,
                'ranges':区间,
                'summary':{'progress':[无活动],'uncertainties':[],'userActions':[]},
            }
            if 结束 is not None:
                def 保存基底():
                    '写出这一份基底报告'
                    报告生成工具.保存(入口,草稿,快照,[],上下文,存储,状态于,设置,盒子)

                层错误=报告生成工具.尝试(入口,0,保存基底)
                if 层错误 is not None:
                    失败={'id':标识,'error':层错误}
            周期表=设置.节奏.周期表()
            下标=0
            for 周期 in 周期表:
                子周期=None if 下标==0 else 周期表[下标-1]
                现在=当前毫秒()
                if 子周期 is None or not 报告窗口工具.可以(入口,下标,现在):
                    下标+=1
                    continue
                子项=报告窗口工具.汇总批(状态于(入口)['view']['reports'],下标,周期,策略,现在)
                if len(子项)==0:
                    下标+=1
                    continue
                if 快照 is None and 入口['汇总快照'] is None and any(项.来源=='model' for 项 in 子项):
                    下标+=1
                    continue
                标识=任务校验工具.校验报告标识(记录工具.新建标识('report'))
                活动=状态于(入口)['activity']
                子区间=[周期工具.报告区间(子,活动) for 子 in 子项]
                if all(一段 is not None for 一段 in 子区间):
                    合并=周期工具.合并区间([段 for 一段 in 子区间 for 段 in 一段])
                else:
                    合并=None
                路由=报告窗口工具.汇总路由(入口)
                第一=子项[0]
                最后=子项[-1]
                来源='no-activity' if all(项.来源=='no-activity' for 项 in 子项) else 'model'
                工具数=0
                工作=0
                子标识=[]
                for 项 in 子项:
                    工具数+=项.工具数
                    工作+=子周期 if 项.工作毫秒 is None else 项.工作毫秒
                    子标识.append(项.标识)
                汇总=dict(草稿)
                汇总['id']=标识
                汇总['level']=下标
                汇总['start']=第一.起点
                汇总['end']=最后.终点
                汇总['source']=来源
                汇总['covered']=最后.已覆盖
                汇总['contextSeq']=最后.上下文序号
                汇总['toolCount']=工具数
                汇总['children']=子标识
                汇总['workMs']=工作
                if 合并 is not None:
                    汇总['ranges']=合并
                def 保存汇总(汇总:dict=汇总,路由:dict|None=路由,子项:list=子项):
                    '写出这一层汇总。默认参数钉住这一轮的值'
                    报告生成工具.保存(入口,汇总,路由,子项,上下文,存储,状态于,设置,盒子)

                层错误=报告生成工具.尝试(入口,下标,保存汇总)
                if 层错误 is not None:
                    失败={'id':标识,'error':层错误}
                下标+=1
            入口['重试'].pop(-1,None)
        except 停止错误:
            return
        except Exception as 错误:
            if 盒子['已停'] or not 盒子['启用']:
                return
            入口['重试'][-1]=当前毫秒()+分钟毫秒
            失败={'id':标识,'error':错误}
        if 失败 is None:
            return
        消息=str(失败['error'])
        if 盒子['已停']:
            return
        if 上下文.sessions.获取(入口['agent'].session.id) is 入口['agent'].session:
            try:
                存储.追加(入口['agent'].session,'plugin:timeline/failure',{
                    'version':1,
                    'sessionId':入口['agent'].session.id,
                    'id':失败['id'],
                    'message':消息,
                })
                报告窗口工具.刷盘(入口,上下文,状态于)
            except Exception as 持久错误:
                上下文.日志.警告('时间线持久化失败：'+str(持久错误))
            上下文.日志.警告('时间线摘要失败，会话还在跑时一分钟后重试：'+消息)

    @staticmethod
    def 尝试(入口:dict,层级:int,跑:可调用)->Exception|None:
        '这一层失败就记一分钟后再试，不把别的层一起丢掉'
        if 入口['停止']:
            raise 停止错误()
        try:
            跑()
            入口['重试'].pop(层级,None)
            return None
        except 停止错误:
            raise
        except Exception as 错误:
            入口['重试'][层级]=当前毫秒()+分钟毫秒
            return 错误

    @staticmethod
    def 保存(入口:dict,报告:dict,快照:dict|None,子项:list,上下文:上下文,存储:时间线存储,状态于:可调用,设置:报告设置,盒子:dict):
        '模型报告先汇总再写。无活动报告直接写'
        if 入口['停止'] or 盒子['已停']:
            raise 停止错误()
        结果=报告
        if 报告['source']=='model':
            if 快照 is None:
                raise 停止错误()
            def 记录(请求:dict):
                '发出之前先把请求记进会话'
                报告窗口工具.刷盘(入口,上下文,状态于)
                if 入口['停止']:
                    raise 停止错误()
                共享前缀=len(子项)==0 and len(请求['messages'])>0 and len(快照['request']['messages'])>0 and 请求['messages'][0] is 快照['request']['messages'][0]
                前缀=快照['prefixLength'] if 共享前缀 else 0
                存储.追加(入口['agent'].session,'plugin:timeline/request',{
                    'version':1,
                    'sessionId':入口['agent'].session.id,
                    'id':报告['id'],
                    'contextSeq':快照['seq'],
                    'prefixLength':前缀,
                    'request':dict(请求,messages=请求['messages'][前缀:]),
                })
            结果=dict(报告)
            def 已停止()->bool:
                '卸下、关闭或这一次被要求停下'
                return 入口['停止'] or 盒子['已停'] or not 盒子['启用']

            结果['summary']=报告摘要工具.汇总报告(上下文.llm,{
                'draft':报告,
                'request':快照['request'],
                'previous':报告窗口工具.获取上一份(状态于(入口),报告['start']),
                'children':子项,
                'settings':设置,
                'record':记录,
                'slot':入口['slot'],
            },已停止)
        if 入口['停止']:
            raise 停止错误()
        报告窗口工具.刷盘(入口,上下文,状态于)
        def 写下(_状态:dict)->dict:
            '覆盖时间用写入时的墙钟'
            if 入口['停止']:
                raise 停止错误()
            报告体=dict(结果)
            报告体['createdAt']=当前毫秒()
            return {'version':1,'sessionId':入口['agent'].session.id,'report':报告体}
        存储.追加(入口['agent'].session,'plugin:timeline/report',写下)
        报告窗口工具.刷盘(入口,上下文,状态于)
