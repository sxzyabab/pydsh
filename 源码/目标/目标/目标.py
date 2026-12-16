'同会话目标域：日志里的目标状态、比较交换变更，以及进程内续跑武装'
import uuid
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 当前毫秒,是否正安全整数
from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...依赖.schemastery import 数字字段
from ...内核.智能体 import 派发器
from ...依赖.cordis import 服务
from .异常 import 目标折叠错误,目标错误
from .折叠 import (
    应用目标事件,
    累加器从投影,
    投影从累加器,
    解码目标变更,
    目标变更引用,
    折叠目标,
)
from .运行时 import 目标变更版本,目标标识,进程内武装,阻塞码模式
from . import (
    域,
    异常,
    折叠,
    类型,
    运行时,
)

配置={
    'defaultMaxGoalRounds':数字字段(默认值=256),
}

def 投影初态():
    '创建前的空检查点'
    return {'current':None,'seenGoalIds':[],'failure':None}

def 投影视图(状态):
    '客户端只看当前目标，不看失败标记'
    return 状态['current']


def 视图从(快照,已接纳轮次,创建于,变更于,武装):
    '把一份持久快照拼成界面看的视图。blockedReason 只在阻塞时出现'
    结果={
        'id':快照['id'],
        'revision':快照['revision'],
        'objective':快照['objective'],
        'phase':快照['phase'],
        'maxGoalRounds':快照['maxGoalRounds'],
        'roundsStarted':已接纳轮次,
        'createdAt':创建于,
        'updatedAt':变更于,
        'activation':武装,
    }
    if 'blockedReason' in 快照:
        结果['blockedReason']=dict(快照['blockedReason'])
    return 结果

def 应用目标投影(状态,事件):
    '按严格回放折一条持久事件。失败留在 failure，不从投影登记表的事件驱动里抛出'
    #已经失败的投影不再吃后续事件
    if 状态['failure'] is not None:
        return 状态
    #只折叠目标变更，以及 source.kind 为 goal 的用户消息
    类型=事件['type']
    if 类型=='goal/change':
        要折叠=True
    elif 类型=='user/message':
        数据=事件['data']
        来源=数据['source'] if 'source' in 数据 else None
        要折叠=来源 is not None and 来源['kind']=='goal'
    else:
        要折叠=False
    if not 要折叠:
        return 状态
    #重放这一条；成功则换成新检查点
    累加器=累加器从投影(状态)
    try:
        应用目标事件(累加器,事件)
    except 目标折叠错误 as 错误:
        下一=dict(状态)
        下一['failure']=f'会话事件 {事件["seq"]} 的目标回放失败：{错误}'
        return 下一
    return 投影从累加器(累加器)

目标投影定义={
    'key':'goal',
    'stateSchema':None,
    'init':投影初态,
    'apply':应用目标投影,
    'wire':{'viewSchema':None,'view':投影视图},
    'stateVersion':6,
}

def 解析轮次上限(上限值):
    '调用方给出的轮次上限必须是正安全整数'
    if not 是否正安全整数(上限值):
        raise 目标错误('轮次上限必须是正安全整数','GOAL_INVALID_MAX_ROUNDS')
    return int(上限值)

def 解析陈述(陈述):
    '目标陈述必须是去掉首尾空白后仍非空的字符串'
    if (not isinstance(陈述,str)) or len(陈述.strip())==0:
        raise 目标错误('目标陈述必须是非空字符串','GOAL_INVALID_OBJECTIVE')
    return 陈述.strip()

@数据类
class 创建规格:
    '校验后的创建输入。写进快照时再拆成 objective 和 maxGoalRounds'
    陈述:str
    轮次上限:int

def 解析创建目标(请求,默认轮次上限):
    '补上部署默认的轮次上限，并校验一次创建请求'
    上限=请求['maxGoalRounds'] if 'maxGoalRounds' in 请求 else None
    if 上限 is None:
        上限=默认轮次上限
    return 创建规格(解析陈述(请求['objective']),解析轮次上限(上限))

def 解析阻塞原因(原因):
    '校验并抄出一份阻塞说明。说明去掉首尾空白'
    记录=原因 if isinstance(原因,dict) else None
    码=记录['code'] if 记录 is not None and 'code' in 记录 else None
    说明=记录['message'] if 记录 is not None and 'message' in 记录 else None
    码合法=isinstance(码,str) and 阻塞码模式.match(码) is not None
    说明合法=isinstance(说明,str) and len(说明.strip())>0
    if not 码合法 or not 说明合法:
        raise 目标错误('阻塞原因需要小写短横线分类码和非空说明','GOAL_INVALID_BLOCK_REASON')
    return {'code':码,'message':说明.strip()}

class 目标插件(服务):
    '目标插件（ctx.goals）。当前目标完全由所属会话日志回放得到'
    依赖=['agents','sessionProjections']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '挂上投影，并在智能体换代、日志追加时维护进程内武装'
        if 配置值 is None:
            配置值={}
        super().__init__(上下文,'goals')
        默认上限=配置值['defaultMaxGoalRounds'] if 'defaultMaxGoalRounds' in 配置值 else None
        if 默认上限 is None:
            默认上限=256
        自身.默认轮次上限=解析轮次上限(默认上限)
        def 智能体已创建(派发对象,载荷,*位置参数):
            '新生命周期不继承上一份武装'
            自身.设置武装(载荷['agent'].session,'disarmed')
        上下文.监听('agent/created',智能体已创建)
        上下文.sessionProjections.登记(目标投影定义)
        def 会话事件(派发对象,会话,事件):
            '自己刚追加的变更采用意图武装，外来变更默认解除'
            if 事件['type']!='goal/change':
                return
            运行时=自身.运行时状态(会话)
            意图=运行时.匹配意图(事件['seq'])
            武装=意图 if 意图 is not None else 'disarmed'
            自身.设置武装(会话,武装)
        上下文.监听('session/event',会话事件)

    def 获取(自身,智能体):
        '读取在线智能体的当前目标。没有当前目标时为空'
        自身.断言实时(智能体)
        return 自身.视图(自身.状态(智能体.session),自身.运行时状态(智能体.session))

    def 解除武装(自身,智能体):
        '去掉进程内续跑权限，不改持久阶段或修订'
        自身.断言实时(智能体)
        自身.设置武装(智能体.session,'disarmed')
        return 自身.视图(自身.状态(智能体.session),自身.运行时状态(智能体.session))

    def 创建(自身,智能体,请求):
        '创建并武装一个目标。已完成的可以被替换，其它阶段必须先清除'
        规格=解析创建目标(请求,自身.默认轮次上限)
        状态,运行时=自身.准备变更(智能体)
        当前=状态['goal'] if 状态 is not None else None
        if 当前 is not None and 当前['phase']!='complete':
            raise 目标错误(f'目标 "{当前["id"]}" 已存在，阶段为 "{当前["phase"]}"','GOAL_ALREADY_EXISTS')
        现在=当前毫秒()
        快照={
            'id':目标标识(f'goal-{uuid.uuid4()}'),
            'revision':1,
            'objective':规格.陈述,
            'phase':'active',
            'maxGoalRounds':规格.轮次上限,
        }
        return 自身.提交快照(智能体,运行时,'create',快照,0,现在,现在,'armed')

    def 编辑(自身,智能体,引用,请求):
        '改陈述和/或轮次上限，不改阶段。引用必须对准当前修订'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态['goal']
        缺陈述='objective' not in 请求 or 请求['objective'] is None
        缺上限='maxGoalRounds' not in 请求 or 请求['maxGoalRounds'] is None
        if 缺陈述 and 缺上限:
            raise 目标错误('编辑目标至少要改陈述或轮次上限','GOAL_INVALID_EDIT')
        快照={
            'id':当前['id'],
            'revision':当前['revision']+1,
            'objective':当前['objective'],
            'phase':当前['phase'],
            'maxGoalRounds':当前['maxGoalRounds'],
        }
        if 'blockedReason' in 当前:
            快照['blockedReason']=dict(当前['blockedReason'])
        if not 缺陈述:
            快照['objective']=解析陈述(请求['objective'])
        if not 缺上限:
            快照['maxGoalRounds']=解析轮次上限(请求['maxGoalRounds'])
        return 自身.提交当前(智能体,当前态,运行时,'edit',快照,运行时.武装)

    def 暂停(自身,智能体,引用):
        '暂停活跃目标并解除自动续跑'
        return 自身.迁移(智能体,引用,'pause',['active'],'paused','disarmed')

    def 恢复(自身,智能体,引用):
        '恢复已停止的目标，或在会话开始后重新武装活跃目标。轮次必须还有余量'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态['goal']
        可恢复=('active','paused','blocked')
        if 当前['phase'] not in 可恢复:
            raise 自身.迁移错误(当前,'resume',可恢复)
        if 当前['phase']=='active' and 运行时.武装=='armed':
            raise 目标错误(f'目标 "{当前["id"]}" 已经处于进行中且已武装','GOAL_INVALID_TRANSITION')
        if 当前态['roundsStarted']>=当前['maxGoalRounds']:
            raise 目标错误(
                f'目标 "{当前["id"]}" 已用完 {当前["maxGoalRounds"]} 轮，恢复前请提高轮次上限',
                'GOAL_INVALID_TRANSITION',
            )
        return 自身.提交当前(智能体,当前态,运行时,'resume',自身.带阶段(当前,'active'),'armed')

    def 完成(自身,智能体,引用):
        '把当前未完成目标标为完成并解除武装'
        return 自身.迁移(智能体,引用,'complete',['active','paused','blocked'],'complete','disarmed')

    def 阻塞(自身,智能体,引用,原因):
        '把活跃目标标为阻塞并解除武装'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态['goal']
        if 当前['phase']!='active':
            raise 自身.迁移错误(当前,'block',['active'])
        快照=自身.带阶段(当前,'blocked')
        快照['blockedReason']=解析阻塞原因(原因)
        return 自身.提交当前(智能体,当前态,运行时,'block',快照,'disarmed')

    def 清除(自身,智能体,引用):
        '清掉当前目标。墓碑和历史留在日志里'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态['goal']
        墓碑={'id':当前['id'],'revision':当前['revision']+1}
        变更={
            'kind':'goal/change',
            'version':目标变更版本,
            'operation':'clear',
            'cleared':墓碑,
            'clearedAt':自身.下一变更时间(当前态),
        }
        自身.提交(智能体,运行时,变更,'disarmed')
        return dict(墓碑)

    def 准备变更(自身,智能体):
        '取出这次变更要用的持久投影和进程内武装'
        自身.断言实时(智能体)
        return 自身.状态(智能体.session),自身.运行时状态(智能体.session)

    def 期望当前(自身,状态,引用):
        '拒绝过期或缺失的当前状态引用'
        if 状态 is None:
            raise 目标错误('当前没有目标','GOAL_NOT_FOUND')
        当前=状态['goal']
        if 引用['id']!=当前['id'] or 引用['revision']!=当前['revision']:
            raise 目标错误(
                f'目标引用 "{引用["id"]}" 修订 {引用["revision"]} 已过期，当前是 "{当前["id"]}" 修订 {当前["revision"]}',
                'GOAL_STALE_REVISION',
            )
        return 状态

    def 断言实时(自身,智能体):
        '必须是注册表里的那一个实例，同 id 的另一份不算'
        if 自身.ctx.agents.获取(智能体.id) is not 智能体:
            raise 目标错误(f'智能体 "{智能体.id}" 不是本注册表中的在线实例','GOAL_AGENT_NOT_LIVE')

    def 状态(自身,会话):
        '读投影登记表里的当前持久投影。未登记或回放失败则抛出'
        投影=自身.ctx.sessionProjections.状态(会话,'goal')
        if 投影 is None:
            raise 目标折叠错误('目标投影未登记')
        if 投影['failure'] is not None:
            raise 目标折叠错误(投影['failure'])
        return 投影['current']

    def 运行时状态(自身,会话):
        '取出进程内武装。第一次见到该会话时为解除'
        运行时=获取内部数据(会话,'目标.进程内武装',None)
        if 运行时 is not None:
            return 运行时
        运行时=进程内武装()
        设置内部数据(会话,'目标.进程内武装',运行时)
        return 运行时

    def 设置武装(自身,会话,武装):
        '武装真有变化时才发出 goal/activation-changed'
        运行时=自身.运行时状态(会话)
        if 运行时.武装==武装:
            return
        运行时.武装=武装
        投影=自身.ctx.sessionProjections.状态(会话,'goal')
        if 投影 is None or 投影['failure'] is not None:
            return
        视图=自身.视图(投影['current'],运行时)
        载荷={'sessionId':会话.id}
        if 视图 is not None:
            载荷['goal']={'id':视图['id'],'revision':视图['revision'],'activation':视图['activation']}
        自身.ctx.广播('goal/activation-changed',载荷)

    def 带阶段(自身,当前,阶段):
        '修订加一，阶段换成给定值。阻塞原因不带到新阶段'
        return {
            'id':当前['id'],
            'revision':当前['revision']+1,
            'objective':当前['objective'],
            'phase':阶段,
            'maxGoalRounds':当前['maxGoalRounds'],
        }

    def 迁移(自身,智能体,引用,操作,允许,阶段,武装):
        '暂停和完成共用的阶段迁移'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态['goal']
        if 当前['phase'] not in 允许:
            raise 自身.迁移错误(当前,操作,允许)
        return 自身.提交当前(智能体,当前态,运行时,操作,自身.带阶段(当前,阶段),武装)

    def 迁移错误(自身,当前,操作,允许):
        '阶段不对时的稳定错误'
        期望=' 或 '.join(允许)
        return 目标错误(
            f'不能对阶段 "{当前["phase"]}" 的目标 "{当前["id"]}" 执行 {操作}，期望 {期望}',
            'GOAL_INVALID_TRANSITION',
        )

    def 提交当前(自身,智能体,状态,运行时,操作,快照,武装):
        '提交一次保留轮次与创建时间的变更'
        return 自身.提交快照(智能体,运行时,操作,快照,状态['roundsStarted'],状态['createdAt'],自身.下一变更时间(状态),武装)

    def 下一变更时间(自身,状态):
        '墙钟回拨时，下一次变更时间不早于上次'
        return max(当前毫秒(),状态['updatedAt'])

    def 提交快照(自身,智能体,运行时,操作,快照,已接纳轮次,创建于,变更于,武装):
        '构造整份快照变更并提交，返回带武装的视图'
        变更={
            'kind':'goal/change',
            'version':目标变更版本,
            'operation':操作,
            'goal':快照,
            'roundsStarted':已接纳轮次,
            'createdAt':创建于,
            'updatedAt':变更于,
        }
        自身.提交(智能体,运行时,变更,武装)
        return 视图从(快照,已接纳轮次,创建于,变更于,运行时.武装)

    def 提交(自身,智能体,运行时,变更,武装):
        '把变更写入会话日志，并在智能体作用域发出 goal/changed'
        引用=目标变更引用(变更)
        会话=智能体.session
        运行时.记下意图(会话.seq,武装)
        try:
            事件=会话.追加('goal/change',变更)
            if 运行时.匹配意图(事件['seq']) is not None:
                运行时.武装=武装
        finally:
            运行时.清除意图()
        视图=自身.视图(自身.状态(会话),运行时)
        通知={'operation':变更['operation'],'ref':dict(引用)}
        if 视图 is not None:
            通知['goal']=视图
        派发器(自身.ctx,智能体).发出('goal/changed',{'change':通知})

    def 视图(自身,状态,运行时):
        '由持久投影和进程内武装拼一份脱离的当前视图'
        if 状态 is None:
            return None
        return 视图从(状态['goal'],状态['roundsStarted'],状态['createdAt'],状态['updatedAt'],运行时.武装)

默认=目标插件
default=目标插件

__all__=[
    '目标插件','默认','配置',
    '应用目标投影','目标投影定义','视图从',
    '目标变更版本','目标错误','目标标识',
    '解码目标变更','折叠目标','目标变更引用',
    '域','异常','折叠','类型','运行时',
]
