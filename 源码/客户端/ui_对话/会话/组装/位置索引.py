'一份会话的回合/步骤时间线和事件到位置的索引'
from ...异常 import 对话错误
from .位置数据存储 import 可变位置数据存储
from .时间线 import 会话位置,时间线重建

__all__=['会话位置索引']

未解析位置={'kind':'unresolved'}

def 步骤数据键(回合,步):
    '步骤数据存储的键'
    return str(回合)+':'+str(步)

def 要求步骤(数据):
    '步骤数据必须带步骤号'
    if 数据.get('kind')=='step' and 数据.get('step') is not None:
        return 数据['step']
    raise 对话错误('conversation Step data "'+str(数据.get('key'))+'" requires a step')

class 会话位置索引(时间线重建):
    '回合和步骤的时间线，以及事件序号到位置的索引'
    def __init__(自身):
        '空时间线'
        自身.坐标={}
        自身.回合序号={}
        自身.回合步骤={}
        自身.时间线={'turnOrder':[],'turns':{}}
        自身.回合数据={}
        自身.步骤数据={}
        自身.变更回合=set()
        自身.当前回合=None
        自身.当前步骤=None

    def 快照(自身):
        '当前这份稳定时间线'
        return 自身.时间线

    def 取走变更回合(自身):
        '拿走这一轮刷新里变过的回合号'
        回合=list(自身.变更回合)
        自身.变更回合.clear()
        return 回合

    def 替换数据(自身,条目列):
        '整表替换定义拥有的位置值，读者身份保留'
        #先按回合和步骤把条目收成两张表
        回合表={}
        步骤表={}
        for 项 in 条目列:
            数据=项['data']
            if 数据['kind']=='turn':
                值表=回合表.get(数据['turn'])
                if 值表 is None:
                    值表={}
                    回合表[数据['turn']]=值表
            else:
                键=步骤数据键(数据['turn'],要求步骤(数据))
                值表=步骤表.get(键)
                if 值表 is None:
                    值表={}
                    步骤表[键]=值表
            当前=值表.get(数据['key'])
            if 当前 is not None and 当前['owner']!=项['owner']:
                raise 对话错误('conversation Location data "'+数据['key']+'" is already owned by '+当前['owner'])
            值表[数据['key']]={'owner':项['owner'],'value':数据['value']}
        #两张表都整表替换，有一处变了就算变了
        变了=False
        回合键=set(自身.回合数据.keys())
        回合键.update(回合表.keys())
        for 回合 in 回合键:
            if 自身.可变回合数据(回合).replace(回合表.get(回合,{})):
                变了=True
        步骤键=set(自身.步骤数据.keys())
        步骤键.update(步骤表.keys())
        for 步 in 步骤键:
            if 自身.可变步骤数据(步).replace(步骤表.get(步,{})):
                变了=True
        return 变了

    def 应用数据(自身,变更列):
        '先删旧的，再写新的'
        变了=False
        for 变更 in 变更列:
            先前=变更['previous']
            if 先前 is None:
                continue
            if 自身.存储于(先前).remove(变更['owner'],先前['key']):
                变了=True
        for 变更 in 变更列:
            下一=变更['next']
            if 下一 is None:
                continue
            if 自身.存储于(下一).set(变更['owner'],下一['key'],下一['value']):
                变了=True
        return 变了

    def 位置于(自身,事件):
        '已收入索引的事件的当前位置。没有回合就落在会话'
        坐标=自身.坐标.get(事件['seq'])
        if 坐标 is None or 坐标.get('location') is None:
            return 会话位置
        return 坐标['location']

    def 回合数据面(自身,回合):
        '回合位置数据存储'
        return 自身.可变回合数据(回合)

    def 步骤数据面(自身,回合,步):
        '步骤位置数据存储'
        return 自身.可变步骤数据(步骤数据键(回合,步))

    def 可变回合数据(自身,回合):
        '没有就建一份回合存储'
        当前=自身.回合数据.get(回合)
        if 当前 is None:
            当前=自身.创建数据存储(回合)
            自身.回合数据[回合]=当前
        return 当前

    def 可变步骤数据(自身,步骤键名):
        '没有就建一份步骤存储。标脏用键里的回合号'
        当前=自身.步骤数据.get(步骤键名)
        if 当前 is None:
            回合=int(步骤键名.split(':',1)[0])
            当前=自身.创建数据存储(回合)
            自身.步骤数据[步骤键名]=当前
        return 当前

    def 创建数据存储(自身,回合):
        '存储变脏时记下回合'
        def 标脏(存储,回合=回合):
            '这个回合的数据变了'
            自身.变更回合.add(回合)
        return 可变位置数据存储(标脏)

    def 存储于(自身,数据):
        '按种类选回合或步骤存储'
        if 数据['kind']=='turn':
            return 自身.可变回合数据(数据['turn'])
        return 自身.可变步骤数据(步骤数据键(数据['turn'],要求步骤(数据)))

    def 解析(自身,序号):
        '序号落到会话、未解析、回合或步骤'
        坐标=自身.坐标.get(序号)
        if 坐标 is None or 坐标.get('turn') is None:
            return 会话位置
        回合=自身.时间线['turns'].get(坐标['turn'])
        if 回合 is None:
            return 未解析位置
        if 坐标.get('step') is None:
            return {'kind':'turn','turn':回合}
        步=自身.回合步骤.get(坐标['turn'],{}).get(坐标['step'])
        if 步 is None:
            return {'kind':'turn','turn':回合}
        return {'kind':'step','turn':回合,'step':步}

    def snapshot(自身):
        '组装器用的快照名'
        return 自身.快照()

    def takeChangedTurns(自身):
        '组装器用的取走名'
        return 自身.取走变更回合()

    def replaceData(自身,条目列):
        '组装器用的替换名'
        return 自身.替换数据(条目列)

    def applyData(自身,变更列):
        '组装器用的应用名'
        return 自身.应用数据(变更列)

    def locationOf(自身,事件):
        '组装器用的位置名'
        return 自身.位置于(事件)

    def rebuild(自身,条目列):
        '组装器用的重建名'
        return 自身.重建(条目列)

    def appendBoundary(自身,事件):
        '组装器用的边界名'
        return 自身.追加边界(事件)

    def appendNonBoundary(自身,事件):
        '组装器用的非边界名'
        自身.追加非边界(事件)

    def removeAssistantTransients(自身,事件列):
        '组装器用的移除名'
        自身.移除助手瞬时(事件列)

    def insertAssistantSettlement(自身,事件):
        '组装器用的结算名'
        自身.插入助手结算(事件)
