'同会话目标域：日志里的目标状态、比较交换变更，以及进程内续跑武装'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import uuid
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...基础设施.通用工具 import 当前毫秒,是否整值数
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ...内核.智能体 import 派发器
lazy from ...依赖.cordis import 服务
lazy from .异常 import 目标折叠错误,目标错误
lazy from ...会话.会话投影 import 投影定义
lazy from .折叠 import 折叠累加器
lazy from .类型 import (
    目标快照,
    目标引用,
    目标视图,
    目标投影状态,
    目标阻塞原因,
    活跃阶段,
    阻塞阶段,
    完成阶段,
    已武装,
    已解除,
)
lazy from .域 import (
    快照变更,
    清除变更,
    创建目标操作,
    编辑目标操作,
    暂停目标操作,
    恢复目标操作,
    完成目标操作,
    阻塞目标操作,
    目标已变更,
)
lazy from .运行时 import 目标标识工具,进程内武装
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...内核.作用域 import 作用域载体
    from .域 import 目标操作,目标变更
    from .类型 import 目标投影

class 目标域配置(BaseModel):
    '目标域的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    默认轮次上限:int=Field(256,alias='defaultMaxGoalRounds',ge=1,description='没给轮次上限时的默认值')

################################ 投影声明 ################################
class 目标投影声明:
    '`goal` 投影的初态、回放与两种视图。检查点是落盘记录，进出都用字典'
    @staticmethod
    def 初态()->dict:
        '创建前的空检查点'
        return {'current':None,'seenGoalIds':[],'failure':None}

    @staticmethod
    def 视图(状态:dict)->dict|None:
        '客户端只看当前目标，不看失败标记'
        return 状态['current']

    @staticmethod
    def 回放(状态:dict,事件:会话事件)->dict:
        '按严格回放折一条持久事件。失败留在 failure，不从投影登记表的事件驱动里抛出'
        #已经失败的投影不再吃后续事件
        if 状态['failure'] is not None:
            return 状态
        #只折叠目标变更，以及 source.kind 为 goal 的用户消息
        类型=事件.类型
        if 类型=='goal/change':
            要折叠=True
        elif 类型=='user/message':
            数据=事件.数据
            来源=数据['source'] if 'source' in 数据 else None
            要折叠=来源 is not None and 来源['kind']=='goal'
        else:
            要折叠=False
        if not 要折叠:
            return 状态
        #重放这一条；成功则换成新检查点，任何解码失败都只落在 failure 上
        try:
            累加器=折叠累加器.从投影(目标投影状态.解析(状态))
            累加器.应用事件(事件)
        except 目标折叠错误 as 错误:
            return {
                'current':状态['current'],
                'seenGoalIds':状态['seenGoalIds'],
                'failure':f'会话事件 {事件.序号} 的目标回放失败：{错误}',
            }
        return 累加器.转投影().转字典()

目标投影定义=投影定义(
    'goal',6,None,目标投影声明.初态,目标投影声明.回放,目标投影声明.视图,
)

################################ 创建输入 ################################
@数据类(frozen=True)
class 创建规格:
    '校验后的创建输入。写进快照时再拆成陈述和轮次上限'
    陈述:str
    轮次上限:int

    @staticmethod
    def 解析陈述(陈述:object)->str:
        '目标陈述必须是去掉首尾空白后仍非空的字符串'
        if (not isinstance(陈述,str)) or len(陈述.strip())==0:
            raise 目标错误('目标陈述必须是非空字符串','GOAL_INVALID_OBJECTIVE')
        return 陈述.strip()

    @staticmethod
    def 解析轮次上限(上限值:object)->int:
        '调用方给出的轮次上限必须是正整数'
        if not 是否整值数(上限值) or 上限值<=0:
            raise 目标错误('轮次上限必须是正整数','GOAL_INVALID_MAX_ROUNDS')
        return int(上限值)

################################ 服务 ################################
class 目标插件(服务):
    '目标插件（ctx.goals）。当前目标完全由所属会话日志回放得到'
    依赖=['agents','sessionProjections']
    Config=目标域配置

    def __init__(自身,上下文:上下文,配置值:目标域配置):
        '挂上投影，并在智能体换代、日志追加时维护进程内武装'
        super().__init__(上下文,'goals')
        自身.默认轮次上限=创建规格.解析轮次上限(配置值.默认轮次上限)
        def 智能体已创建(派发对象:作用域载体,载荷:dict,*位置参数:object):
            '新生命周期不继承上一份武装'
            自身.设置武装(载荷['agent'].session,已解除())
        上下文.监听('agent/created',智能体已创建)
        上下文.sessionProjections.登记(目标投影定义)
        def 会话事件(派发对象:作用域载体,会话:会话,事件:会话事件):
            '自己刚追加的变更采用意图武装，外来变更默认解除'
            if 事件.类型!='goal/change':
                return
            运行时=自身.运行时状态(会话)
            意图=运行时.匹配意图(事件.序号)
            自身.设置武装(会话,意图 if 意图 is not None else 已解除())
        上下文.监听('session/event',会话事件)

    def 获取(自身,智能体:object)->目标视图|None:
        '读取在线智能体的当前目标。没有当前目标时为空'
        自身.断言实时(智能体)
        return 自身.视图(自身.状态(智能体.session),自身.运行时状态(智能体.session))

    def 解除武装(自身,智能体:object)->目标视图|None:
        '去掉进程内续跑权限，不改持久阶段或修订'
        自身.断言实时(智能体)
        自身.设置武装(智能体.session,已解除())
        return 自身.视图(自身.状态(智能体.session),自身.运行时状态(智能体.session))

    def 创建(自身,智能体:object,陈述:object,轮次上限:object|None=None)->目标视图:
        '创建并武装一个目标。已完成的可以被替换，其它阶段必须先清除'
        上限=自身.默认轮次上限 if 轮次上限 is None else 创建规格.解析轮次上限(轮次上限)
        规格=创建规格(创建规格.解析陈述(陈述),上限)
        状态,运行时=自身.准备变更(智能体)
        当前=None if 状态 is None else 状态.快照
        if 当前 is not None and not isinstance(当前.阶段,完成阶段):
            raise 目标错误(
                f'目标 "{当前.标识}" 已存在，阶段为 "{当前.阶段.线上值}"',
                'GOAL_ALREADY_EXISTS',
            )
        现在=当前毫秒()
        快照=目标快照(目标标识工具.目标标识(f'goal-{uuid.uuid4()}'),1,规格.陈述,活跃阶段(),规格.轮次上限)
        return 自身.提交快照(智能体,运行时,创建目标操作(),快照,0,现在,现在,已武装())

    def 编辑(自身,智能体:object,引用:目标引用,陈述:object|None=None,轮次上限:object|None=None)->目标视图:
        '改陈述和/或轮次上限，不改阶段。引用必须对准当前修订'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态.快照
        if 陈述 is None and 轮次上限 is None:
            raise 目标错误('编辑目标至少要改陈述或轮次上限','GOAL_INVALID_EDIT')
        新陈述=当前.陈述 if 陈述 is None else 创建规格.解析陈述(陈述)
        新上限=当前.轮次上限 if 轮次上限 is None else 创建规格.解析轮次上限(轮次上限)
        return 自身.提交当前(智能体,当前态,运行时,编辑目标操作(),当前.编辑为(新陈述,新上限),运行时.武装)

    def 暂停(自身,智能体:object,引用:目标引用)->目标视图:
        '暂停活跃目标并解除自动续跑'
        return 自身.迁移(智能体,引用,暂停目标操作(),已解除())

    def 恢复(自身,智能体:object,引用:目标引用)->目标视图:
        '恢复已停止的目标，或在会话开始后重新武装活跃目标。轮次必须还有余量'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态.快照
        操作=恢复目标操作()
        if not isinstance(当前.阶段,操作.迁移源):
            raise 自身.迁移错误(当前,操作)
        if isinstance(当前.阶段,活跃阶段) and isinstance(运行时.武装,已武装):
            raise 目标错误(f'目标 "{当前.标识}" 已经处于进行中且已武装','GOAL_INVALID_TRANSITION')
        if 当前态.已接纳轮次>=当前.轮次上限:
            raise 目标错误(
                f'目标 "{当前.标识}" 已用完 {当前.轮次上限} 轮，恢复前请提高轮次上限',
                'GOAL_INVALID_TRANSITION',
            )
        快照=当前.迁移到(活跃阶段)
        return 自身.提交当前(智能体,当前态,运行时,操作,快照,已武装())

    def 完成(自身,智能体:object,引用:目标引用)->目标视图:
        '把当前未完成目标标为完成并解除武装'
        return 自身.迁移(智能体,引用,完成目标操作(),已解除())

    def 阻塞(自身,智能体:object,引用:目标引用,原因:目标阻塞原因)->目标视图:
        '把活跃目标标为阻塞并解除武装'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态.快照
        操作=阻塞目标操作()
        if not isinstance(当前.阶段,操作.迁移源):
            raise 自身.迁移错误(当前,操作)
        快照=当前.迁移到(阻塞阶段,原因)
        return 自身.提交当前(智能体,当前态,运行时,操作,快照,已解除())

    def 清除(自身,智能体:object,引用:目标引用)->目标引用:
        '清掉当前目标。墓碑和历史留在日志里'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态.快照
        墓碑=目标引用(当前.标识,当前.修订+1)
        自身.提交(智能体,运行时,清除变更(墓碑,自身.下一变更时间(当前态)),已解除())
        return 墓碑

    def 准备变更(自身,智能体:object)->tuple:
        '取出这次变更要用的持久投影和进程内武装'
        自身.断言实时(智能体)
        return 自身.状态(智能体.session),自身.运行时状态(智能体.session)

    def 期望当前(自身,状态:目标投影|None,引用:目标引用)->目标投影:
        '拒绝过期或缺失的当前状态引用'
        if 状态 is None:
            raise 目标错误('当前没有目标','GOAL_NOT_FOUND')
        当前=状态.快照
        期望=引用
        if 期望.标识!=当前.标识 or 期望.修订!=当前.修订:
            raise 目标错误(
                f'目标引用 "{期望.标识}" 修订 {期望.修订} 已过期，当前是 "{当前.标识}" 修订 {当前.修订}',
                'GOAL_STALE_REVISION',
            )
        return 状态

    def 断言实时(自身,智能体:object):
        '必须是注册表里的那一个实例，同 id 的另一份不算'
        if 自身.ctx.agents.获取(智能体.id) is not 智能体:
            raise 目标错误(f'智能体 "{智能体.id}" 不是本注册表中的在线实例','GOAL_AGENT_NOT_LIVE')

    def 状态(自身,会话:会话)->目标投影|None:
        '读投影登记表里的当前持久投影。未登记或回放失败则抛出'
        投影=自身.ctx.sessionProjections.状态(会话,'goal')
        if 投影 is None:
            raise 目标折叠错误('目标投影未登记')
        状态=目标投影状态.解析(投影)
        if 状态.失败 is not None:
            raise 目标折叠错误(状态.失败)
        return 状态.当前

    def 运行时状态(自身,会话:会话)->进程内武装:
        '取出进程内武装。第一次见到该会话时为解除'
        运行时=获取内部数据(会话,'目标.进程内武装',None)
        if 运行时 is not None:
            return 运行时
        运行时=进程内武装()
        设置内部数据(会话,'目标.进程内武装',运行时)
        return 运行时

    def 设置武装(自身,会话:会话,武装:已武装|已解除):
        '武装真有变化时才发出 goal/activation-changed'
        运行时=自身.运行时状态(会话)
        if 运行时.武装==武装:
            return
        运行时.武装=武装
        投影=自身.ctx.sessionProjections.状态(会话,'goal')
        if 投影 is None:
            return
        状态=目标投影状态.解析(投影)
        if 状态.失败 is not None:
            return
        视图=自身.视图(状态.当前,运行时)
        载荷={'sessionId':会话.id}
        if 视图 is not None:
            载荷['goal']={'id':视图.标识,'revision':视图.修订,'activation':视图.武装.线上值}
        自身.ctx.广播('goal/activation-changed',载荷)

    def 迁移(自身,智能体:object,引用:目标引用,操作:目标操作,武装:已武装|已解除)->目标视图:
        '暂停和完成共用的阶段迁移'
        状态,运行时=自身.准备变更(智能体)
        当前态=自身.期望当前(状态,引用)
        当前=当前态.快照
        if not isinstance(当前.阶段,操作.迁移源):
            raise 自身.迁移错误(当前,操作)
        return 自身.提交当前(智能体,当前态,运行时,操作,当前.迁移到(操作.迁移目标),武装)

    def 迁移错误(自身,当前:目标快照,操作:目标操作)->目标错误:
        '阶段不对时的稳定错误'
        期望=' 或 '.join(阶段.线上值 for 阶段 in 操作.迁移源)
        return 目标错误(
            f'不能对阶段 "{当前.阶段.线上值}" 的目标 "{当前.标识}" 执行 {操作.线上值}，期望 {期望}',
            'GOAL_INVALID_TRANSITION',
        )

    def 提交当前(自身,智能体:object,状态:目标投影,运行时:进程内武装,操作:目标操作,快照:目标快照,武装:已武装|已解除)->目标视图:
        '提交一次保留轮次与创建时间的变更'
        return 自身.提交快照(
            智能体,
            运行时,
            操作,
            快照,
            状态.已接纳轮次,
            状态.创建于,
            自身.下一变更时间(状态),
            武装,
        )

    def 下一变更时间(自身,状态:目标投影)->int:
        '墙钟回拨时，下一次变更时间不早于上次'
        return max(当前毫秒(),状态.变更于)

    def 提交快照(自身,智能体:object,运行时:进程内武装,操作:目标操作,快照:目标快照,已接纳轮次:int,创建于:int,变更于:int,武装:已武装|已解除)->目标视图:
        '构造整份快照变更并提交，返回带武装的视图'
        变更=快照变更(操作,快照,已接纳轮次,创建于,变更于)
        自身.提交(智能体,运行时,变更,武装)
        return 目标视图.从快照(快照,已接纳轮次,创建于,变更于,运行时.武装)

    def 提交(自身,智能体:object,运行时:进程内武装,变更:目标变更,武装:已武装|已解除):
        '把变更写入会话日志，并在智能体作用域发出 goal/changed'
        引用=变更.引用()
        会话=智能体.session
        运行时.记下意图(会话.seq,武装)
        try:
            事件=会话.追加('goal/change',变更.转字典())
            if 运行时.匹配意图(事件.序号) is not None:
                运行时.武装=武装
        finally:
            运行时.清除意图()
        操作=变更.操作
        通知=目标已变更(操作,引用,自身.视图(自身.状态(会话),运行时))
        派发器(自身.ctx,智能体).发出('goal/changed',{'change':通知})

    def 视图(自身,状态:目标投影|None,运行时:进程内武装)->目标视图|None:
        '由持久投影和进程内武装拼一份脱离的当前视图'
        if 状态 is None:
            return None
        return 目标视图.从快照(
            状态.快照,
            状态.已接纳轮次,
            状态.创建于,
            状态.变更于,
            运行时.武装,
        )

default=目标插件
