'团队服务的插件装配：配置校验、投影登记与任务板接线'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ....依赖.schemastery import 正整数字段,布尔字段,字典字段
from ....依赖.cordis import 服务
from ..异常 import 团队参数非法,团队身份不足,团队写入未确认,团队根不可达
from ..投影.日志 import 团队日志
from ..投影.投影 import 团队投影定义
from ..投影.谱系 import 根智能体
from ..任务.任务板 import 团队任务板
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话
    from ..任务.任务 import 创建任务请求,更新任务请求,团队任务视图

__all__=[
    '智能体团队插件','配置','团队服务',
]

默认最大任务=256

# 队友改用子智能体后不再支持的部署配置，出现即大声失败
已移除配置键=('maxMembers','maxMessageBytes','disposalTimeoutMs')

配置=字典字段(字典结构={
    'maxTasks':正整数字段(默认值=默认最大任务),
    'defaultEnabled':布尔字段(默认值=False),
})


def _正限制(名:str,限制值:object)->int:
    '校验一个正整数部署限制'
    if isinstance(限制值,bool) or not isinstance(限制值,int) or 限制值<1:
        raise 团队参数非法(f'{名} 必须是正整数')
    return 限制值


class 团队服务(服务):
    '以精确在线 Lead 会话日志为后台的 Agent Teams 服务'
    依赖=['agents','sessions','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '校验配置、登记投影并接线任务板'
        super().__init__(上下文,'agentTeams')
        if 配置值 is None:
            配置值={}
        for 键 in 已移除配置键:
            if 键 in 配置值:
                raise 团队参数非法(
                    f'agent-team: {键} 已不再支持；队友现在是子智能体，'
                    '请改用子智能体限额与收件箱投递'
                )
        最大任务=默认最大任务
        if 'maxTasks' in 配置值:
            最大任务=配置值['maxTasks']
        自身.最大任务数=_正限制('maxTasks',最大任务)
        自身.默认启用='defaultEnabled' in 配置值 and 配置值['defaultEnabled'] is True#只有字面 True 才算开启

        def 装投影()->object:
            '登记 Team 投影，并在本纤程拆除时卸下'
            return 上下文.sessionProjections.登记(团队投影定义)

        上下文.副作用(装投影,'agentTeams.projection()')
        自身.日志=团队日志(上下文,自身._投影)
        自身.任务板=团队任务板(上下文,自身.日志,自身.最大任务数)
        if 自身.默认启用:
            自身._启用新根()

    def _投影(自身,会话:会话)->dict:
        '读取本会话的 Team 投影状态；未登记时为空状态'
        状态=自身.ctx.sessionProjections.状态(会话,'agentTeam')
        if 状态 is None:
            return {}
        return 状态

    def _启用新根(自身):
        '为没有保存过选择的新根会话保存一次开启，恢复不套用部署默认'
        def 智能体已创建(派发对象:object,载荷:dict,*_其余:object):
            '只有启动创建的根才套用部署默认'
            智能体=载荷['agent']
            来源=载荷['source'] if 'source' in 载荷 else None
            头=智能体.session.header
            出身=头['origin'] if 'origin' in 头 else None
            if 来源!='startup' or 出身=='subagent':
                return
            投影=自身._投影(智能体.session)
            if 'enabled' in 投影:
                return
            自身._保存选择(智能体,True)

        自身.ctx.监听('agent/created',智能体已创建)

    def 是否启用(自身,调用方:object)->bool:
        '读取调用方所在子智能体树共享的 Team 选择'
        return 自身._已启用(自身._领队(调用方).session)

    def _已启用(自身,会话:会话)->bool:
        '本会话投影里的 Team 选择；没有保存过选择按关闭处理'
        投影=自身._投影(会话)
        return 'enabled' in 投影 and 投影['enabled'] is True

    def 试是否启用(自身,调用方:object)->bool:
        '不抛地读取 Team 选择；没有在线运行时根的智能体按关闭处理'
        try:
            return 自身.是否启用(调用方)
        except 团队根不可达:
            return False

    def 设置启用(自身,智能体:object,启用:bool):
        '''保存一个根会话的 Team 选择，不停止子级也不删除任务。

        选择在等待落盘之前生效；重复保存同一选择不再追加记录'''
        领队=自身._领队(智能体)
        if 领队 is not 智能体:
            raise 团队身份不足('请从根会话切换 Team 模式')
        自身._保存选择(领队,启用)

    def _保存选择(自身,领队:object,启用:bool):
        '追加一次开关变更并刷盘；重复保存同一选择不再追加'
        投影=自身._投影(领队.session)
        if 'enabled' in 投影 and 投影['enabled'] is 启用:
            return
        领队.session.追加('team/mode',{'enabled':启用})
        if 自身.ctx.sessions.落盘(领队.session) is not True:
            raise 团队写入未确认(
                'Team 模式选择已可见，但持久化未确认；再保存一次同一选择可把它刷下去'
            )

    def 创建任务(自身,调用方:object,请求:创建任务请求)->团队任务视图:
        '在 Team Lead 日志中创建一条无主待办'
        return 自身.任务板.创建(调用方,自身._领队(调用方),请求)

    def 获取任务(自身,调用方:object,标识:str)->团队任务视图:
        '返回一条任务，含已删除墓碑'
        return 自身.任务板.获取(自身._领队(调用方),标识)

    def 列出任务(自身,调用方:object)->list:
        '按数字创建顺序列出当前未删除任务'
        return 自身.任务板.列表(自身._领队(调用方))

    def 更新任务(自身,调用方:object,请求:更新任务请求)->团队任务视图:
        'compare-and-set 一次已授权的任务状态转换'
        return 自身.任务板.更新(调用方,自身._领队(调用方),请求)

    def _领队(自身,智能体:object)->object:
        '解析调用方所在的 Team 根'
        return 根智能体(自身.ctx,智能体)


class 智能体团队插件:
    '构造并登记团队服务'
    依赖=['agents','sessions','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        团队服务(自身.上下文,自身.配置值)

default=智能体团队插件
