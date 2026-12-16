from .聊天设置 import 折叠时机表

__all__=['折叠时机表','呈现策略源','导出呈现策略']

策略底={
    'compact':{
        'mode':'compact',
        'foldCompletedTurns':True,
        'stepGrouping':'collapsed',
        'liveProcessDetail':False,
        'settledReasoningPreview':False,
    },
    'standard':{
        'mode':'standard',
        'foldCompletedTurns':True,
        'stepGrouping':'collapsed',
        'liveProcessDetail':True,
        'settledReasoningPreview':True,
    },
    'detailed':{
        'mode':'detailed',
        'foldCompletedTurns':True,
        'stepGrouping':'history',
        'liveProcessDetail':True,
        'settledReasoningPreview':True,
    },
    'verbose':{
        'mode':'verbose',
        'foldCompletedTurns':False,
        'stepGrouping':'none',
        'liveProcessDetail':False,
        'settledReasoningPreview':True,
    },
}


def 带时机(折叠时机):
    '四档都带上同一份收起时机。同一对选择始终是同一份对象'
    结果={}
    for 模式,策略 in 策略底.items():
        副本=dict(策略)
        副本['collapseTiming']=折叠时机
        结果[模式]=副本
    return 结果


时机策略={
    'completion':带时机('completion'),
    'next-input':带时机('next-input'),
}


class 呈现策略源:
    '呈现策略的读订面。不自己订阅，快照跟着转录策略的两份偏好走'
    def __init__(自身,上下文,转录):
        '记下转录策略与广播来源'
        自身.上下文=上下文
        自身.转录=转录
        自身.上次=时机策略[转录.读折叠时机()][转录.读模式()]

    def 读快照(自身):
        '按当前模式和收起时机取稳定策略。同一对选择始终是同一份对象'
        return 时机策略[自身.转录.读折叠时机()][自身.转录.读模式()]

    def 订(自身,监听):
        '转录档或收起时机变了就通知，两份偏好都没变就不叫'
        def 变化(*_忽略):
            '广播不带载荷，先比对这一份策略'
            下一=自身.读快照()
            if 下一 is 自身.上次:
                return
            自身.上次=下一
            监听()
        return 自身.上下文.监听('chat/transcript-changed',变化)


def 导出呈现策略(上下文,转录):
    '不自己订阅。快照跟着转录策略的两份偏好走'
    return 呈现策略源(上下文,转录)
