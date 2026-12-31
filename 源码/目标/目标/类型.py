'目标域的值对象。线上键与校验都挂在字段声明上'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.值 import 解析数据类,字段
lazy from .异常 import 目标折叠错误,目标错误

阻塞码模式=re.compile(r'^[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z',re.ASCII)#阻塞分类码：小写短横线

################################ 校验工具 ################################
class 目标校验工具:
    '目标域字段的自定义校验'
    @staticmethod
    def 校验阻塞码(值:str)->str:
        '阻塞分类码必须是小写短横线'
        if 阻塞码模式.fullmatch(值) is None:
            raise ValueError('必须是小写短横线')
        return 值

################################ 判别值 ################################
@数据类(frozen=True)
class 活跃阶段:
    '目标正在接受续跑轮次'
    线上值='active'


@数据类(frozen=True)
class 暂停阶段:
    '目标被暂停，不再自动续跑'
    线上值='paused'


@数据类(frozen=True)
class 阻塞阶段:
    '目标被标记阻塞，带一条阻塞说明'
    线上值='blocked'


@数据类(frozen=True)
class 完成阶段:
    '目标已经完成'
    线上值='complete'


@数据类(frozen=True)
class 已武装:
    '允许本进程自动续跑这个目标'
    线上值='armed'


@数据类(frozen=True)
class 已解除:
    '不允许自动续跑这个目标'
    线上值='disarmed'


################################ 持久载荷值 ################################
@解析数据类(错误=目标折叠错误)
class 目标阻塞原因:
    '阻塞说明。码给机器路由，说明给人看'
    码:str=字段(键名='code',校验=目标校验工具.校验阻塞码)
    说明:str=字段(键名='message',最小长度=1,首尾无空白=True)

    @classmethod
    def 从输入(类,原因:object)->目标阻塞原因:
        '从工具或驱动交来的说明造阻塞原因。说明去掉首尾空白'
        记录=原因 if isinstance(原因,dict) else None
        码=记录['code'] if 记录 is not None and 'code' in 记录 else None
        说明=记录['message'] if 记录 is not None and 'message' in 记录 else None
        码合法=isinstance(码,str) and 阻塞码模式.match(码) is not None
        说明合法=isinstance(说明,str) and len(说明.strip())>0
        if not 码合法 or not 说明合法:
            raise 目标错误('阻塞原因需要小写短横线分类码和非空说明','GOAL_INVALID_BLOCK_REASON')
        return 类(码,说明.strip())


@解析数据类(错误=目标折叠错误)
class 目标引用:
    '一次比较交换用的目标修订身份'
    标识:str=字段(键名='id',最小长度=1)
    修订:int=字段(键名='revision',最小值=1)


@解析数据类(错误=目标折叠错误)
class 目标快照:
    '每次非清除变更写入的完整持久状态'
    标识:str=字段(键名='id',最小长度=1)
    修订:int=字段(键名='revision',最小值=1)
    陈述:str=字段(键名='objective',最小长度=1,首尾无空白=True)
    阶段:活跃阶段|暂停阶段|阻塞阶段|完成阶段=字段(键名='phase')
    轮次上限:int=字段(键名='maxGoalRounds',最小值=1)
    阻塞原因:目标阻塞原因|None=字段(键名='blockedReason',默认值=None)

    def __post_init__(自身):
        '阻塞原因只在阻塞阶段出现，且阻塞阶段必须给出'
        if isinstance(自身.阶段,阻塞阶段)!=(自身.阻塞原因 is not None):
            raise 目标折叠错误('目标快照的阻塞原因只允许且必须在阻塞阶段出现')

    def 迁移到(自身,阶段类型:type,原因:目标阻塞原因|None=None)->目标快照:
        '修订加一，阶段换成给定变体。旧阻塞原因不带到新阶段'
        return 目标快照(自身.标识,自身.修订+1,自身.陈述,阶段类型(),自身.轮次上限,原因)

    def 编辑为(自身,陈述:str,轮次上限:int)->目标快照:
        '修订加一，只换陈述与轮次上限，阶段和阻塞原因原样保留'
        return 目标快照(自身.标识,自身.修订+1,陈述,自身.阶段,轮次上限,自身.阻塞原因)

    def 要求同一定义(自身,当前:目标快照,操作:object):
        '除编辑以外的操作不得改陈述或轮次上限'
        if 自身.陈述!=当前.陈述 or 自身.轮次上限!=当前.轮次上限:
            raise 目标折叠错误(f'目标操作 {操作.线上值} 不能修改陈述或轮次上限')

    def 要求引用是下一修订(自身,引用:目标引用,操作:object):
        '引用必须是同一目标的下一修订'
        if 引用.标识!=自身.标识 or 引用.修订!=自身.修订+1:
            raise 目标折叠错误(f'目标操作 {操作.线上值} 必须把当前目标的修订推进一')


@解析数据类(错误=目标折叠错误)
class 目标视图:
    '当前目标。持久字段来自日志，武装只活在本进程'
    标识:str=字段(键名='id',最小长度=1)
    修订:int=字段(键名='revision',最小值=1)
    陈述:str=字段(键名='objective',最小长度=1,首尾无空白=True)
    阶段:活跃阶段|暂停阶段|阻塞阶段|完成阶段=字段(键名='phase')
    轮次上限:int=字段(键名='maxGoalRounds',最小值=1)
    已接纳轮次:int=字段(键名='roundsStarted',最小值=0)
    创建于:int=字段(键名='createdAt',最小值=0)
    变更于:int=字段(键名='updatedAt',最小值=0)
    武装:已武装|已解除=字段(键名='activation')
    阻塞原因:目标阻塞原因|None=字段(键名='blockedReason',默认值=None)

    def __post_init__(自身):
        '阻塞原因只在阻塞阶段出现，且阻塞阶段必须给出'
        if isinstance(自身.阶段,阻塞阶段)!=(自身.阻塞原因 is not None):
            raise 目标折叠错误('目标视图的阻塞原因只允许且必须在阻塞阶段出现')

    @classmethod
    def 从快照(类,快照:目标快照,已接纳轮次:int,创建于:int,变更于:int,武装:已武装|已解除)->目标视图:
        '把一份持久快照拼成界面看的视图'
        return 类(
            快照.标识,
            快照.修订,
            快照.陈述,
            快照.阶段,
            快照.轮次上限,
            已接纳轮次,
            创建于,
            变更于,
            武装,
            快照.阻塞原因,
        )


@解析数据类(错误=目标折叠错误)
class 目标投影:
    '检查点里的当前目标。不含进程内武装'
    快照:目标快照=字段(键名='goal')
    已接纳轮次:int=字段(键名='roundsStarted',最小值=0)
    创建于:int=字段(键名='createdAt',最小值=0)
    变更于:int=字段(键名='updatedAt',最小值=0)


@解析数据类(错误=目标折叠错误)
class 目标投影状态:
    '投影登记表保存的检查点。失败记下第一次回放失败'
    当前:目标投影|None=字段(键名='current')
    已见标识:tuple=字段(键名='seenGoalIds')
    失败:str|None=字段(键名='failure')
