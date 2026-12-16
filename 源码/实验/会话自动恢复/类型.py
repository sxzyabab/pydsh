'''自动恢复对外的值：启动策略、候选进度、一次运行的报告，以及视图帧。

这些都是跨线值，一律 dict，键保持上游原文；本包不另造类型去包装它们
'''
from .异常 import 会话自动恢复错误

__all__=[
    '策略表','候选状态表','可报告状态表','构造候选','构造报告条目','生成初始视图',
]

#启动时对一个被中断会话的处理：恢复并继续、列出来等人决定、直接忘掉
策略表=('resume','ask','off')

#一个候选的进度：等人决定、等恢复空位、正在恢复、恢复结束
候选状态表=('awaiting-decision','queued','resuming','resumed','failed')

#只有这两种算结束，才进这一次运行的报告
可报告状态表=('resumed','failed')

def 构造候选(会话标识,标题,状态):
    '一个启动候选。标题缺席时不留这个键，与线协议上省略键等价'
    if 状态 not in 候选状态表:
        raise 会话自动恢复错误(f'会话自动恢复：候选状态必须是 {候选状态表} 之一，收到的是 {状态!r}')
    条目={'sessionId':会话标识,'status':状态}
    if 标题 is not None:
        条目['title']=标题
    return 条目

def 构造报告条目(候选,状态,错误,错误码):
    '一次运行里已结束的候选。错误与错误码都缺席时不留键'
    条目={'sessionId':候选['sessionId'],'status':状态}
    if 候选.get('title') is not None:
        条目['title']=候选['title']
    if 错误 is not None:
        条目['error']=错误
    if 错误码 is not None:
        条目['errorCode']=错误码
    return 条目

def 生成初始视图(选择上限):
    '构造完成而还没扫描过的视图。前一次运行按已稳定处理，直到存储里读出真值'
    return {'previousRun':'settled','selectionLimit':选择上限,'items':[],'earlierRuns':[]}
