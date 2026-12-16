'持久目标变更的回放。日志里的载荷保持字典，回放过程用累加器对象'
from ...基础设施.通用工具 import 是否正安全整数,是否非负安全整数
from ...基础设施.通用工具 import 紧凑json编码
from .运行时 import 目标变更版本,目标标识,阻塞码模式
from .异常 import 目标折叠错误

快照操作=frozenset(('create','edit','pause','resume','complete','block'))
阶段集合=frozenset(('active','paused','blocked','complete'))
可恢复阶段=frozenset(('active','paused','blocked'))
阻塞原因键=frozenset(('code','message'))
引用键=frozenset(('id','revision'))
清除变更键=frozenset(('cleared','clearedAt','kind','operation','version'))
快照变更键=frozenset(('createdAt','goal','kind','operation','roundsStarted','updatedAt','version'))
阻塞快照键=frozenset(('blockedReason','id','maxGoalRounds','objective','phase','revision'))
普通快照键=frozenset(('id','maxGoalRounds','objective','phase','revision'))

class 折叠累加器:
    '一段日志的可变回放状态。检查点进出时再换成投影字典'
    def __init__(自身):
        自身.快照=None
        自身.已接纳轮次=0
        自身.创建于=None
        自身.变更于=None
        自身.最近引用=None
        自身.已见标识=set()

def 累加器从投影(状态):
    '从检查点造一份累加器。投影不保留最近引用'
    累加器=折叠累加器()
    累加器.已见标识=set(状态['seenGoalIds'])
    当前=状态['current']
    if 当前 is None:
        return 累加器
    累加器.快照=当前['goal']
    累加器.已接纳轮次=当前['roundsStarted']
    累加器.创建于=当前['createdAt']
    累加器.变更于=当前['updatedAt']
    return 累加器

def 投影从累加器(累加器):
    '把累加器收成检查点。有快照却缺时间戳说明折叠坏了'
    if 累加器.快照 is None:
        当前=None
    else:
        if 累加器.创建于 is None or 累加器.变更于 is None:
            raise 目标折叠错误('当前目标折叠缺少时间戳')
        当前={
            'goal':累加器.快照,
            'roundsStarted':累加器.已接纳轮次,
            'createdAt':累加器.创建于,
            'updatedAt':累加器.变更于,
        }
    return {'current':当前,'seenGoalIds':list(累加器.已见标识),'failure':None}

def 要求整数(整数,字段,最小):
    '日志入口：正或非负的安全整数，布尔不算'
    合格,界限=(是否正安全整数,'正') if 最小==1 else (是否非负安全整数,'非负')
    if not 合格(整数):
        raise 目标折叠错误(f'目标变更的 {字段} 必须是{界限}安全整数')
    return int(整数)

def 解码阻塞原因(阻塞记录):
    '解码一条已经规范化的阻塞说明'
    if (not isinstance(阻塞记录,dict)) or frozenset(阻塞记录.keys())!=阻塞原因键:
        raise 目标折叠错误('目标变更的 goal.blockedReason 必须恰好有 code、message')
    码=阻塞记录['code']
    说明=阻塞记录['message']
    if (not isinstance(码,str)) or 阻塞码模式.match(码) is None:
        raise 目标折叠错误('目标变更的 goal.blockedReason.code 必须是小写短横线')
    if (not isinstance(说明,str)) or len(说明.strip())==0 or 说明!=说明.strip():
        raise 目标折叠错误('目标变更的 goal.blockedReason.message 必须非空且已去掉首尾空白')
    return {'code':码,'message':说明}

def 解码快照(原始快照):
    '解码并校验一份快照。键集必须和阶段一致'
    if not isinstance(原始快照,dict):
        raise 目标折叠错误('目标变更的 goal 必须是对象')
    标识=原始快照['id'] if 'id' in 原始快照 else None
    if (not isinstance(标识,str)) or len(标识)==0:
        raise 目标折叠错误('目标变更的 goal.id 必须是非空字符串')
    陈述=原始快照['objective'] if 'objective' in 原始快照 else None
    if (not isinstance(陈述,str)) or len(陈述.strip())==0 or 陈述!=陈述.strip():
        raise 目标折叠错误('目标变更的 goal.objective 必须非空且已去掉首尾空白')
    阶段=原始快照['phase'] if 'phase' in 原始快照 else None
    if (not isinstance(阶段,str)) or 阶段 not in 阶段集合:
        raise 目标折叠错误('目标变更的 goal.phase 无效')
    期望键=阻塞快照键 if 阶段=='blocked' else 普通快照键
    if frozenset(原始快照.keys())!=期望键:
        raise 目标折叠错误(f'阶段 {阶段} 的目标快照必须恰好有这些字段：{",".join(sorted(期望键))}')
    快照={
        'id':目标标识(原始快照['id']),
        'revision':要求整数(原始快照['revision'],'goal.revision',1),
        'objective':陈述,
        'phase':阶段,
        'maxGoalRounds':要求整数(原始快照['maxGoalRounds'],'goal.maxGoalRounds',1),
    }
    if 阶段=='blocked':
        快照['blockedReason']=解码阻塞原因(原始快照['blockedReason'])
    return 快照

def 解码引用(引用记录):
    '解码清除墓碑上的引用'
    if (not isinstance(引用记录,dict)) or frozenset(引用记录.keys())!=引用键:
        raise 目标折叠错误('目标清除墓碑必须恰好有 id 和 revision')
    标识=引用记录['id'] if 'id' in 引用记录 else None
    if (not isinstance(标识,str)) or len(标识)==0:
        raise 目标折叠错误('目标清除墓碑的 id 必须是非空字符串')
    return {'id':目标标识(引用记录['id']),'revision':要求整数(引用记录['revision'],'cleared.revision',1)}

def 解码目标变更(变更记录):
    '解码自称目标变更的值。不是本事件则返回空；是本事件但畸形则失败'
    if (not isinstance(变更记录,dict)) or ('kind' not in 变更记录) or 变更记录['kind']!='goal/change':
        return None
    #只接受钉死的载荷版本
    版本=变更记录['version'] if 'version' in 变更记录 else None
    if 版本!=目标变更版本:
        raise 目标折叠错误(f'不支持的目标变更版本 {版本}')
    操作=变更记录['operation'] if 'operation' in 变更记录 else None
    #clear 按清除键解码墓碑和时间
    if 操作=='clear':
        if frozenset(变更记录.keys())!=清除变更键:
            raise 目标折叠错误('目标清除变更必须恰好有这些字段：'+','.join(sorted(清除变更键)))
        return {
            'kind':'goal/change',
            'version':目标变更版本,
            'operation':'clear',
            'cleared':解码引用(变更记录['cleared']),
            'clearedAt':要求整数(变更记录['clearedAt'],'clearedAt',0),
        }
    #快照操作按快照键解码，拒绝更新早于创建
    if (not isinstance(操作,str)) or 操作 not in 快照操作:
        raise 目标折叠错误('目标变更的 operation 无效')
    if frozenset(变更记录.keys())!=快照变更键:
        raise 目标折叠错误('目标快照变更必须恰好有这些字段：'+','.join(sorted(快照变更键)))
    创建于=要求整数(变更记录['createdAt'],'createdAt',0)
    更新于=要求整数(变更记录['updatedAt'],'updatedAt',0)
    if 更新于<创建于:
        raise 目标折叠错误('目标变更的 updatedAt 不能早于 createdAt')
    return {
        'kind':'goal/change',
        'version':目标变更版本,
        'operation':操作,
        'goal':解码快照(变更记录['goal']),
        'roundsStarted':要求整数(变更记录['roundsStarted'],'roundsStarted',0),
        'createdAt':创建于,
        'updatedAt':更新于,
    }

def 目标来源(来源):
    '把消息来源收成合法的目标轮次来源。其它来源返回空'
    if 来源 is None:
        return None
    种类=来源['kind'] if 'kind' in 来源 else None
    if 种类!='goal':
        return None
    目标号=来源['goalId'] if 'goalId' in 来源 else None
    if (not isinstance(目标号,str)) or len(目标号)==0:
        raise 目标折叠错误('目标消息来源无效')
    try:
        修订号=要求整数(来源['revision'] if 'revision' in 来源 else None,'source.revision',1)
        轮次号=要求整数(来源['round'] if 'round' in 来源 else None,'source.round',1)
    except 目标折叠错误:
        raise 目标折叠错误('目标消息来源无效')
    return {'kind':'goal','goalId':目标号,'revision':修订号,'round':轮次号}

def 要求同一定义(当前,下一,操作):
    '除 edit 以外的操作不得改陈述或轮次上限'
    if 下一['objective']!=当前['objective'] or 下一['maxGoalRounds']!=当前['maxGoalRounds']:
        raise 目标折叠错误(f'目标操作 {操作} 不能修改陈述或轮次上限')

def 要求下一修订(当前,下一,操作):
    '下一条必须是同一目标的下一修订'
    if 下一['id']!=当前['id'] or 下一['revision']!=当前['revision']+1:
        raise 目标折叠错误(f'目标操作 {操作} 必须把当前目标的修订推进一')

#每个操作要求的源阶段与目标阶段。create 不能走迁移校验，单独拦
迁移表={
    'pause':(('active',),'paused'),
    'resume':(可恢复阶段,'active'),
    'complete':(('active','paused','blocked'),'complete'),
    'block':(('active',),'blocked'),
}


def 校验快照迁移(状态,变更,当前):
    '用前一累加器校验一次非创建的快照操作'
    #修订、时间和已接纳轮次必须沿用当前目标
    下一=变更['goal']
    操作=变更['operation']
    要求下一修订(当前,下一,操作)
    if 状态.变更于 is None:
        raise 目标折叠错误('当前目标折叠缺少 updatedAt')
    计数被改=(变更['createdAt']!=状态.创建于
        or 变更['updatedAt']<状态.变更于
        or 变更['roundsStarted']!=状态.已接纳轮次)
    if 计数被改:
        raise 目标折叠错误(f'目标操作 {操作} 没有保留当前的轮次与时间')
    #edit 不得改阶段或阻塞原因
    if 操作=='edit':
        当前原因=当前.get('blockedReason')
        if 下一['phase']!=当前['phase'] or 紧凑json编码(下一.get('blockedReason'))!=紧凑json编码(当前原因):
            raise 目标折叠错误('编辑目标不能修改阶段或阻塞原因')
        return
    if 操作=='create':
        raise 目标折叠错误('创建不能按当前目标的迁移来校验')
    #按迁移表核对源阶段和目标阶段，resume 还要预算未用完
    规则=迁移表.get(操作)
    if 规则 is None:
        raise 目标折叠错误(f'未知的目标快照操作 {操作}')
    允许源,目标阶段=规则
    要求同一定义(当前,下一,操作)
    预算耗尽=操作=='resume' and 状态.已接纳轮次>=下一['maxGoalRounds']
    if 当前['phase'] not in 允许源 or 下一['phase']!=目标阶段 or 预算耗尽:
        raise 目标折叠错误(f'{操作} 的阶段迁移无效，或轮次预算已用完')

def 目标变更引用(变更):
    '返回这条变更携带的修订身份'
    if 变更['operation']=='clear':
        return 变更['cleared']
    return {'id':变更['goal']['id'],'revision':变更['goal']['revision']}

def 应用目标变更(状态,变更):
    '校验一条已解码变更并写进累加器'
    引用=目标变更引用(变更)
    #清除要求已有当前目标，墓碑修订加一，然后清空快照
    if 变更['operation']=='clear':
        当前=状态.快照
        if 当前 is None:
            raise 目标折叠错误('清除目标时必须已有当前目标')
        要求下一修订(当前,变更['cleared'],变更['operation'])
        if 状态.变更于 is None:
            raise 目标折叠错误('当前目标折叠缺少 updatedAt')
        if 变更['clearedAt']<状态.变更于:
            raise 目标折叠错误('清除时间不能早于当前目标的最近变更')
        状态.快照=None
        状态.已接纳轮次=0
        状态.创建于=None
        状态.变更于=None
        状态.最近引用=引用
        return
    #创建只接受没见过的活跃目标，其它动词交给迁移校验
    if 变更['operation']=='create':
        快照=变更['goal']
        挡住未完成=状态.快照 is not None and 状态.快照['phase']!='complete'
        创建非法=(快照['revision']!=1 or 快照['phase']!='active' or 变更['roundsStarted']!=0 or 挡住未完成 or 快照['id'] in 状态.已见标识)
        if 创建非法:
            raise 目标折叠错误('创建目标必须是新的、修订为 1 的活跃目标，且轮次为 0')
        状态.已见标识.add(快照['id'])
    else:
        当前=状态.快照
        if 当前 is None:
            raise 目标折叠错误(f'目标操作 {变更["operation"]} 必须已有当前目标')
        校验快照迁移(状态,变更,当前)
    #通过后覆盖快照、轮次和时间
    状态.快照=变更['goal']
    状态.已接纳轮次=变更['roundsStarted']
    状态.创建于=变更['createdAt']
    状态.变更于=变更['updatedAt']
    状态.最近引用=引用

def 应用目标事件(状态,事件):
    '把一条会话事件应用到累加器。无关事件不动状态'
    #goal/change 必须解得出目标变更，否则这行日志不能回放
    种类=事件['type'] if 'type' in 事件 else None
    if 种类=='goal/change':
        数据=事件['data'] if 'data' in 事件 else None
        变更=解码目标变更(数据)
        if 变更 is None:
            序号=事件['seq'] if 'seq' in 事件 else None
            raise 目标折叠错误(f'会话事件 {序号} 的目标变更 kind 无效')
        应用目标变更(状态,变更)
        return
    #只有带目标来源的用户消息会推进已接纳轮次
    if 种类!='user/message':
        return
    数据=事件['data'] if 'data' in 事件 else None
    来源字段=数据['source'] if (数据 is not None and 'source' in 数据) else None
    来源=目标来源(来源字段)
    if 来源 is None:
        return
    #来源必须是活跃目标的下一接纳轮次，且不超过上限
    当前=状态.快照
    轮次对不上=(当前 is None or 当前['phase']!='active' or 来源['goalId']!=当前['id'] or 来源['revision']!=当前['revision'] or 来源['round']!=状态.已接纳轮次+1 or 来源['round']>当前['maxGoalRounds'])
    if 轮次对不上:
        序号=事件['seq'] if 'seq' in 事件 else None
        raise 目标折叠错误(f'会话事件 {序号} 的目标轮次不是活跃目标的下一接纳轮次')
    状态.已接纳轮次=来源['round']

def 折叠目标(事件列表):
    '从一段连续会话事件折叠当前目标。结果不含进程内武装'
    状态=折叠累加器()
    for 事件 in 事件列表:
        应用目标事件(状态,事件)
    结果={'roundsStarted':状态.已接纳轮次}
    if 状态.快照 is not None:
        结果['goal']=dict(状态.快照)
        if 'blockedReason' in 状态.快照:
            结果['goal']['blockedReason']=dict(状态.快照['blockedReason'])
    if 状态.创建于 is not None:
        结果['createdAt']=状态.创建于
    if 状态.变更于 is not None:
        结果['updatedAt']=状态.变更于
    if 状态.最近引用 is not None:
        结果['lastRef']=dict(状态.最近引用)
    return 结果
