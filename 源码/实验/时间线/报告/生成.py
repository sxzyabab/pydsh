'会话还在跑的时候按经过时间出报告。停用后不再发新请求，进行中的请求在下一块停下'
import json
from ....基础设施.通用工具 import 当前毫秒
from ..异常 import 时间线错误
from ..策略.策略 import 分钟毫秒,语言文本,输出语言
from ..策略.周期 import 活动区间,合并区间,报告周期,报告区间
from ..记录.记录 import 新建标识
from ..记录.校验任务 import 校验报告标识
from .摘要 import 汇总报告
from .窗口 import (
    _可以,_上一份,_基底到期,_基底结束,_基底起点,
    _汇总批,_汇总路由,_设置快照,_刷盘,
)


class 停止错误(时间线错误):
    '报告被关掉或插件卸下。不当成需要一分钟后重试的失败'
    def __init__(自身):
        '没有额外说明'
        super().__init__('时间线区间报告已停止')


编码=json.dumps


def _跑(入口,上下文,配置,存储,状态于,盒子,武装,泵):
    '丢到 D2。返回的函数才是线程目标'
    def 目标():
        '跑完这一次之后把空位让出来'
        try:
            _检查(入口,上下文,配置,存储,状态于,盒子)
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


def _检查(入口,上下文,配置,存储,状态于,盒子):
    '一次操作锁住当时的周期和提示，包括它产出的汇总'
    标识=校验报告标识(新建标识('report'))
    失败=None
    try:
        if 状态于(入口)['lastReportEnd']>入口['上次结束']:
            _刷盘(入口,上下文,状态于)
        设置=_设置快照(配置)
        策略=编码([设置['intervalMs'],*设置['rollupFactors']])
        快照=入口['快照']
        计数=状态于(入口)['toolCount'] if 快照 is None else 快照['toolCount']
        现在=当前毫秒()
        结束=None
        if _可以(入口,0,现在) and _基底到期(入口,现在,设置['intervalMs'],状态于):
            结束=_基底结束(入口,现在,状态于)
        状态=状态于(入口)
        起点=_基底起点(入口,状态,现在)
        区间=活动区间(状态['activity'],起点,现在 if 结束 is None else 结束)
        工作毫秒=0
        for 从,到 in 区间:
            工作毫秒+=到-从
        if 起点==入口['上次结束']:
            工作毫秒+=状态['activity']['olderWorkMs']
        无活动=语言文本[输出语言(设置['language'],设置['uiLanguage'])]['noActivity']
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
                _保存(入口,草稿,快照,[],上下文,存储,状态于,设置,盒子)

            层错误=_尝试(入口,0,保存基底)
            if 层错误 is not None:
                失败={'id':标识,'error':层错误}
        周期表=报告周期(设置)
        下标=0
        for 周期 in 周期表:
            子周期=None if 下标==0 else 周期表[下标-1]
            现在=当前毫秒()
            if 子周期 is None or not _可以(入口,下标,现在):
                下标+=1
                continue
            子项=_汇总批(状态于(入口)['view']['reports'],下标,周期,策略,现在)
            if len(子项)==0:
                下标+=1
                continue
            if 快照 is None and 入口['汇总快照'] is None and any(项['source']=='model' for 项 in 子项):
                下标+=1
                continue
            标识=校验报告标识(新建标识('report'))
            活动=状态于(入口)['activity']
            子区间=[报告区间(子,活动) for 子 in 子项]
            if all(一段 is not None for 一段 in 子区间):
                合并=合并区间([段 for 一段 in 子区间 for 段 in 一段])
            else:
                合并=None
            路由=_汇总路由(入口)
            第一=子项[0]
            最后=子项[-1]
            来源='no-activity' if all(项['source']=='no-activity' for 项 in 子项) else 'model'
            工具数=0
            工作=0
            子标识=[]
            for 项 in 子项:
                工具数+=项['toolCount']
                工作+=项['workMs'] if 'workMs' in 项 else 子周期
                子标识.append(项['id'])
            汇总=dict(草稿)
            汇总['id']=标识
            汇总['level']=下标
            汇总['start']=第一['start']
            汇总['end']=最后['end']
            汇总['source']=来源
            汇总['covered']=最后['covered']
            汇总['contextSeq']=最后['contextSeq']
            汇总['toolCount']=工具数
            汇总['children']=子标识
            汇总['workMs']=工作
            if 合并 is not None:
                汇总['ranges']=合并
            def 保存汇总(汇总=汇总,路由=路由,子项=子项):
                '写出这一层汇总。默认参数钉住这一轮的值'
                _保存(入口,汇总,路由,子项,上下文,存储,状态于,设置,盒子)

            层错误=_尝试(入口,下标,保存汇总)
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
        #会话还挂在这棵树上才写失败
        try:
            存储.追加(入口['agent'].session,'plugin:timeline/failure',{
                'version':1,
                'sessionId':入口['agent'].session.id,
                'id':失败['id'],
                'message':消息,
            })
            _刷盘(入口,上下文,状态于)
        except Exception as 持久错误:
            上下文.日志.警告('时间线持久化失败：'+str(持久错误))
        上下文.日志.警告('时间线摘要失败，会话还在跑时一分钟后重试：'+消息)


def _尝试(入口,层级,跑):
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


def _保存(入口,报告,快照,子项,上下文,存储,状态于,设置,盒子):
    '模型报告先汇总再写。无活动报告直接写'
    if 入口['停止'] or 盒子['已停']:
        raise 停止错误()
    结果=报告
    if 报告['source']=='model':
        if 快照 is None:
            raise 停止错误()
        def 记录(请求):
            '发出之前先把请求记进会话'
            _刷盘(入口,上下文,状态于)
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
        def 已停止():
            '卸下、关闭或这一次被要求停下'
            return 入口['停止'] or 盒子['已停'] or not 盒子['启用']

        结果['summary']=汇总报告(上下文.llm,{
            'draft':报告,
            'request':快照['request'],
            'previous':_上一份(状态于(入口),报告['start']),
            'children':子项,
            'settings':设置,
            'record':记录,
        },已停止)
    if 入口['停止']:
        raise 停止错误()
    _刷盘(入口,上下文,状态于)
    def 写下(_状态):
        '覆盖时间用写入时的墙钟'
        if 入口['停止']:
            raise 停止错误()
        报告体=dict(结果)
        报告体['createdAt']=当前毫秒()
        return {'version':1,'sessionId':入口['agent'].session.id,'report':报告体}
    存储.追加(入口['agent'].session,'plugin:timeline/report',写下)
    _刷盘(入口,上下文,状态于)
