'轻量压缩后端：用 token 计量做压力、保留与摘要收敛计价；summarize 为唯一子类钩子'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
lazy from ..压缩 import 压缩引擎,压缩触发
lazy from ..压缩 import 手动压缩错误,压缩正忙
lazy from ...模型后端.llm import 上下文窗口溢出码,错误结束,中止结束
lazy from ...会话.会话投影 import 投影定义
lazy from .异常 import 基础压缩错误,目标压力配置错误
lazy from .配置 import (
    压缩配置,
    路由目标,
    目标政策,
)
lazy from .区间 import (
    表面压缩事务,
    区间依赖,
    压缩入口,
    压缩选项,
    整表面稳定,
    所选跨度稳定,
    闭区间,
)
lazy from .摘要器 import 摘要工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...内核.作用域 import 作用域载体
    from .区间 import 压缩事务结果,区间依赖 as 区间依赖类型,摘要输入
    from .摘要器 import 摘要产出

__all__=[
    '基础压缩插件','基础压缩错误',
    '目标压力配置错误','表面压缩事务','摘要工具',
]


class 基础压缩配置(BaseModel):
    '服务级默认值与精确目标覆盖。交叉校验与 压缩配置.解析配置 一致'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    阈值比例:float|None=Field(None,alias='thresholdRatio',description='压力阈值比例')
    余量令牌:int|None=Field(None,alias='headroomTokens',ge=0,description='压缩余量 token')
    保留尾部:bool|None=Field(None,alias='retainTail',description='检查点后是否保留原始消息尾部')
    保留比例:float|None=Field(None,alias='retainRatio',description='按比例保留最近上下文')
    保留令牌:int|None=Field(None,alias='retainTokens',ge=0,description='按绝对令牌数保留最近上下文')
    引用比例:float|None=Field(None,alias='quoteRatio',description='检查点引用近期对话的窗口比例')
    引用令牌:int|None=Field(None,alias='quoteTokens',ge=0,description='检查点引用近期对话的绝对上限')
    摘要提供方:str|None=Field(None,alias='summarizationProvider',description='摘要模型的提供方')
    摘要模型:str|None=Field(None,alias='summarizationModel',description='摘要模型名')
    最大令牌:int|None=Field(None,alias='maxTokens',ge=1,description='生成上限')
    溢出重试:int|None=Field(None,alias='maxOverflowRetries',ge=0,description='溢出后的重试次数')
    模型政策:list[dict]=Field(default_factory=list,alias='modelPolicies',description='按路由目标的精确覆盖，逐条结构由解析配置校验')
    自动:bool|None=Field(None,alias='auto',description='是否挂自动压缩')

    @field_validator('阈值比例','保留比例','引用比例')
    @classmethod
    def 核对比例(类,待验:float|None)->float|None:
        '比例都落在 (0, 1] 内'
        if 待验 is not None and not (0<待验<=1):
            raise ValueError('比例必须在 (0, 1] 内')
        return 待验

    @field_validator('模型政策')
    @classmethod
    def 核对政策表(类,待验:list)->list:
        '同一路由只能有一条覆盖；每条本身的结构由 压缩配置.解析配置 再核'
        见过=set()
        for 条目 in 待验:
            if not isinstance(条目,dict):
                raise ValueError('modelPolicies 的每一条必须是对象')
            键=条目.get('provider','')+'\u0000'+条目.get('model','')
            if 键 in 见过:
                raise ValueError(f'模型政策重复：{条目.get("provider")}/{条目.get("model")}')
            见过.add(键)
        return 待验

    @model_validator(mode='after')
    def 核对互斥(自身)->基础压缩配置:
        '保留比例与保留令牌互斥；摘要提供方与模型要成对'
        if 自身.保留比例 is not None and 自身.保留令牌 is not None:
            raise ValueError('retainRatio 与 retainTokens 互斥')
        if (自身.摘要提供方 is None)!=(自身.摘要模型 is None):
            raise ValueError('summarizationProvider 与 summarizationModel 必须成对设置')
        return 自身


class 基础压缩插件(压缩引擎):
    '轻量压缩后端：用 token 计量做压力、保留、被引用源事件与摘要收敛计价；summarize 为唯一子类定制钩子'
    依赖=['llm','tokenMeter','sessions','sessionProjections']
    Config=基础压缩配置

    def __init__(自身,上下文:上下文,配置值:基础压缩配置):
        '以 compaction 名安装，解析并冻结配置；auto 时挂自动监听'
        super().__init__(上下文)
        自身.配置=压缩配置.解析配置(配置值.model_dump(by_alias=True,exclude_none=True))
        自身.警告过的压力目标=set()

        def 已答路由初态(会话头:object,继承事件数:int|None):
            '还没有助手消息时没有已答路由'
            return None

        def 已答路由应用(状态:路由目标|None,事件:会话事件)->路由目标|None:
            '只根据助手消息上的提供方与模型推进。缺字段则保持原状态'
            if 事件.类型!='assistant/message':
                return 状态
            数据=事件.数据
            if 'message' not in 数据:
                return 状态
            消息=数据['message']
            if type(消息) is not dict or 'source' not in 消息:
                return 状态
            来源=消息['source']
            if type(来源) is not dict or 'provider' not in 来源 or 'model' not in 来源:
                return 状态
            提供方=来源['provider']
            模型=来源['model']
            if type(状态) is 路由目标 and 状态.提供方==提供方 and 状态.模型==模型:
                return 状态
            return 路由目标(提供方,模型)

        def 已答路由视图(状态:路由目标|None)->dict|None:
            '客户端看见的已答路由。没有时是 None'
            if 状态 is None:
                return None
            return {'provider':状态.提供方,'model':状态.模型}

        上下文.sessionProjections.登记(投影定义(
            'compactionAnsweredRoute',1,None,已答路由初态,已答路由应用,已答路由视图,None,
        ))
        if 自身.配置.自动:
            自身._登记自动压缩()

    @staticmethod
    def 获取已路由目标(会话:会话)->路由目标|None:
        '返回精确路由或 None'
        请求头=会话.请求头()
        配置值=请求头['config'] if 请求头 is not None and 'config' in 请求头 else None
        return 路由目标.从配置(配置值)

    def 获取对话目标(自身,智能体:object)->路由目标|None:
        '已答路由优先，其次最近请求头，再次智能体选项'
        已答=自身.ctx.sessionProjections.状态(智能体.session,'compactionAnsweredRoute')
        if type(已答) is 路由目标:
            return 已答
        路由结果=基础压缩插件.获取已路由目标(智能体.session)
        if 路由结果 is not None:
            return 路由结果
        选项=智能体.options if 智能体.options is not None else {}
        return 路由目标.从配置(选项)

    def _登记自动压缩(自身):
        'compactIfNeeded 保持动态分发，以便子类覆盖在事件时生效'
        上下文=自身.ctx
        上下文.监听('agent/pre-step',自身._步进前)
        上下文.监听('agent/status',自身._状态监听)
        上下文.监听('session/event',自身._会话事件)
        上下文.监听('agent/request-finish',自身._请求结束)

    def _记结果(自身,结果:压缩事务结果,触发:str):
        '信息级记录遮蔽节点与估算 token'
        区间=结果.被遮蔽区间
        遮蔽序号=结果.被遮蔽序号 if 结果.被遮蔽序号 is not None else ()
        自身.ctx.日志.信息(
            '压缩（'+触发+'）：遮蔽了 '+str(len(遮蔽序号))
            +' 个表面节点（seq '+str(区间.起点)+'-'+str(区间.终点)
            +'，约 '+str(结果.被遮蔽令牌)+' tokens）'
        )

    def _步进前(自身,派发对象:作用域载体,载荷:dict,下一步:可调用)->object:
        '跑压力压缩后交给下一环。压缩失败不得打断回合'
        智能体=载荷['agent']
        try:
            结果=自身.按需压缩(智能体,'pressure')
            if 结果 is not None:
                自身._记结果(结果,'step pressure')
        except Exception as 错误:
            if isinstance(错误,目标压力配置错误):#同一目标的压力配置只警告一次
                if 错误.目标键 in 自身.警告过的压力目标:
                    return 下一步()
                自身.警告过的压力目标.add(错误.目标键)
            消息=str(错误)
            自身.ctx.日志.警告('step compaction failed: '+消息+'; continuing the turn')
        return 下一步()

    def _状态监听(自身,派发对象:作用域载体,载荷:dict,*其余参数:object):
        '空闲则清溢出计数'
        智能体=载荷['agent']
        状态=载荷['status']
        if 状态=='idle':
            设置内部数据(智能体,'基础压缩.溢出重试',0)

    def _会话事件(自身,派发对象:作用域载体,会话:会话,事件:会话事件):
        '只看助手消息；成功响应清计数'
        if 事件.类型!='assistant/message':
            return
        智能体表=自身.ctx.获取服务('agents',False)
        if 智能体表 is None:
            return
        智能体=智能体表.获取(会话.id)
        if 智能体 is None:
            return
        设置内部数据(智能体,'基础压缩.溢出重试',0)

    def _请求结束(自身,派发对象:作用域载体,载荷:dict,下一步:可调用)->dict|None:
        '上下文溢出则尝试压缩并重试；其余结束原因原样交给下一环'
        #不是上下文溢出，或还没有已路由目标，就原样交给下一环
        结束=载荷['reason']
        if not (isinstance(结束,错误结束) or isinstance(结束,中止结束)):
            return 下一步()
        if 结束.失败码!=上下文窗口溢出码:
            return 下一步()
        智能体=载荷['agent']
        目标=基础压缩插件.获取已路由目标(智能体.session)
        if 目标 is None:
            return 下一步()
        政策=压缩配置.解析目标政策(自身.配置,目标)
        重试次数=获取内部数据(智能体,'基础压缩.溢出重试',0)
        if 重试次数>=政策.溢出重试:
            return 下一步()
        #压缩前记下表面代数；失败但表面已经推进时仍重试原请求
        代数=智能体.session.surface.replaceGeneration
        try:
            结果=自身.按需压缩(智能体,'context-overflow')
        except Exception as 恢复错误:
            消息=str(恢复错误)
            if 智能体.session.surface.replaceGeneration>代数:
                自身.ctx.日志.警告(
                    '上下文溢出压缩在耐久表面已有进展后失败：'+消息
                    +'；正从替换后的表面重试'
                )
                设置内部数据(智能体,'基础压缩.溢出重试',重试次数+1)
                return {'kind':'retry'}
            取消文案='保留原来的请求错误'
            自身.ctx.日志.警告('上下文溢出压缩失败：'+消息+'；'+取消文案)#没有耐久进展就保留原错误
            return 下一步()
        #表面没推进就放弃；否则记一次恢复并重试
        if 智能体.session.surface.replaceGeneration<=代数:
            return 下一步()
        if 结果 is not None:
            自身._记结果(结果,'context overflow recovery')
        设置内部数据(智能体,'基础压缩.溢出重试',重试次数+1)
        return {'kind':'retry'}

    def 摘要(自身,输入:摘要输入,智能体:object)->摘要产出:
        '经 llm.stream 摘要重放对话区间；覆盖本钩子可换成模板或远程摘要器'
        目标=自身.获取对话目标(智能体)
        if 目标 is None:
            配置值=自身.配置
        else:
            配置值=压缩配置.解析目标政策(自身.配置,目标)
        return 摘要工具.经语言模型摘要(自身.ctx,配置值,输入,智能体)

    def 按需压缩(自身,智能体:object,触发:str)->压缩事务结果|None:
        '两种触发都为最近一次耐久已路由请求信封计价。没有可压缩区间时返回 None。配置失败直接抛出'
        #没有已路由目标就无法选政策；不认识的触发直接失败
        目标=基础压缩插件.获取已路由目标(智能体.session)
        if 目标 is None:
            return None
        政策=压缩配置.解析目标政策(自身.配置,目标)
        计量器=自身.ctx.tokenMeter
        计量=计量器.测量(智能体.session)
        if 触发 not in 压缩触发:
            raise ValueError('压缩触发种类不认识：'+repr(触发))
        修剪=自身.ctx.获取服务('toolResultPruner')#没装修剪器时本包仍要能单独组合

        #溢出不保留尾部，能压就只压一次
        if 触发=='context-overflow':
            if 修剪 is not None:
                修剪.修剪会话(智能体.session)
                计量=计量器.测量(智能体.session)
            区间=闭区间.选择可压缩区间(智能体.session,计量,0)#不保留尾，尽量缩
            if 区间 is None:
                return None
            return 自身.压缩区间(区间.起点,区间.终点,智能体,0)#溢出恢复不引用对话

        #压力路径先核对窗口和锁，低于阈值则不摘要
        模型信息=自身.ctx.llm.解析模型信息(目标.提供方,目标.模型)
        上下文容量=None if 模型信息 is None else 模型信息.上下文
        压缩入口.校验会话无活动(智能体.session,'automatic pressure compaction')
        目标键=目标.拼路由键()
        if 上下文容量 is None:
            raise 目标压力配置错误(
                目标键,
                'compaction-basic：'+目标键+' 没有上下文容量；'
                +'请在该适配器模型上配置 contextWindow',
            )
        默认最大=模型信息.默认最大令牌
        请求头=智能体.session.请求头()
        if 请求头 is not None and 'config' in 请求头 and 'maxTokens' in 请求头['config'] and 请求头['config']['maxTokens'] is not None:
            预留=请求头['config']['maxTokens']
        elif 默认最大 is not None:
            预留=默认最大
        else:
            预留=0
        规格=目标政策.解析压缩规格(政策,上下文容量.上下文窗口,预留)
        if not 规格.是否达到阈值(计量.合计令牌):
            return None
        if 修剪 is not None:#已经超过阈值，才先做无模型修剪
            修剪.修剪会话(智能体.session)
            计量=计量器.测量(智能体.session)
        if not 规格.是否达到阈值(计量.合计令牌):
            return None

        #每次压力检查只摘要一次；一次压缩后仍高于阈值就如实报错
        区间=闭区间.选择可压缩区间(智能体.session,计量,规格.保留令牌)
        if 区间 is None:
            return None
        结果=自身.压缩区间(区间.起点,区间.终点,智能体,规格.引用令牌)
        计量=计量器.测量(智能体.session)
        if not 规格.是否达到阈值(计量.合计令牌):
            return 结果
        raise 基础压缩错误(
            '压缩后仍高于阈值（'+str(计量.合计令牌)
            +' 估算 token >= 阈值 '+str(规格.阈值令牌)+'）'
        )

    def 压缩区间(自身,起点:int,终点:int,智能体:object,引用令牌:int=0)->压缩事务结果:
        '返回成功的耐久压缩结果'
        return 表面压缩事务.执行(
            自身.区间依赖(),
            智能体.session,
            起点,
            终点,
            智能体,
            压缩选项('current-turn',整表面稳定(),引用令牌=引用令牌),#回合内，且整表面必须稳定
        )

    def 立即压缩(自身,智能体:object,来源命令标识:str|None=None)->压缩事务结果|None:
        '没有可安全有用区间时为 None。空闲任务在调用线程里跑完'
        def 维护任务(智能体信号:object)->压缩事务结果|None:
            '跑区间事务。调用方会传入一个参数，这里跑完为止'
            区间=闭区间.选择可压缩区间(
                智能体.session,
                自身.ctx.tokenMeter.测量(智能体.session),
                0,#不强制保留尾
            )
            if 区间 is None:
                return None
            def 刷盘()->bool:
                '把会话写到耐久存储'
                return 自身.ctx.sessions.flush(智能体.session)
            选项=压缩选项(None,所选跨度稳定(),来源命令标识,刷盘)#None 表示回合之间的独立事务
            return 表面压缩事务.执行(
                自身.区间依赖(),
                智能体.session,
                区间.起点,
                区间.终点,
                智能体,
                选项,
            )
        try:
            return 智能体.执行维护(维护任务)
        except 手动压缩错误:
            raise
        except Exception as 错误:
            raise 压缩正忙(
                '手动压缩要求智能体空闲，且没有即将唤醒的排队工作',
                错误,
            ) from 错误

    def 区间依赖(自身)->区间依赖类型:
        '返回压缩表面区间的注入容器：计量器、摘要钩子、失败恢复'
        return 区间依赖(自身.ctx.tokenMeter,自身.摘要,自身._摘要失败恢复)

    def _摘要失败恢复(自身,错误:object,智能体:object,源事件序号:tuple)->object:
        '把摘要失败交给 compaction/summary-error 瀑布'
        载荷={
            'session':智能体.session,
            'sourceEventSeqs':list(源事件序号),
            'error':错误,
        }
        return 自身.ctx.链式拦截('compaction/summary-error',载荷,基础压缩插件._无法恢复)

    @staticmethod
    def _无法恢复(*位置参数:object)->bool:
        '瀑布落到内建则无法恢复'
        return False

default=基础压缩插件#框架默认导出
