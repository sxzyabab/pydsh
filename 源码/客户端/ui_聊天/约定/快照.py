__all__=['空聊天快照']

空列表=[]


def 空节点快照(键=None):
    '还没有节点'
    return None


def 空底快照(键=None):
    '还没有贴底'
    return False


def 空过程快照(键=None):
    '还没有回合过程'
    return None


def 空回合节点快照(回合=None,种类=None):
    '这一回合还没有节点'
    return 空列表


def 空节点值():
    '全部节点。空快照是空列表'
    return 空列表


def 空取回合(回合=None):
    '按回合取位置。空快照没有'
    return 空列表


def 空取步(回合=None,步=None):
    '按步骤取位置。空快照没有'
    return 空列表


def 空导航项():
    '导航项。空快照没有'
    return 空列表


空聊天快照={
    'order':空列表,
    'nodes':{
        'get':空节点快照,
        'bottom':空底快照,
        'process':空过程快照,
        'turnData':空回合节点快照,
        'values':空节点值,
    },
    'locations':{
        'getTurn':空取回合,
        'getStep':空取步,
    },
    'navigation':{
        'items':空导航项,
    },
    'timeline':{'turnOrder':空列表,'turns':{}},
    'legacy':{
        'nodes':空列表,
        'turnTimings':{},
        'turnEnds':{},
        'partial':None,
        'runningCalls':空列表,
    },
}
