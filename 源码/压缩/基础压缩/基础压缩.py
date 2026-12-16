'轻量压缩后端：用 token 计量做压力、保留与摘要收敛计价；summarize 为唯一子类钩子'
from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...依赖.schemastery import 字符串字段,整数字段,数字字段,布尔字段,列表字段
from ..压缩 import 压缩引擎,压缩触发
from ..压缩 import 手动压缩错误,压缩正忙
from ...模型后端.llm import 上下文窗口溢出码
from .异常 import 基础压缩错误,目标压力配置错误
from .配置 import (
    解析压缩规格,
    解析配置,
    解析目标政策,
    路由目标,
)
from .区间 import (
    校验无活动压缩,
    压缩表面区间,
    选择可压缩区间,
    区间依赖,
    压缩选项,
)
from .摘要器 import 经语言模型摘要

__all__=[
    '基础压缩插件','基础压缩错误',
    '解析压缩规格','解析配置','解析目标政策','目标压力配置错误',
    '校验无活动压缩','压缩表面区间','选择可压缩区间','经语言模型摘要',
]

模型政策模式={
    'provider':字符串字段(可空=False),
    'model':字符串字段(可空=False),
    'thresholdRatio':数字字段(),
    'headroomTokens':整数字段(),
    'retainRatio':数字字段(),
    'retainTokens':整数字段(),
    'summarizationProvider':字符串字段(),
    'summarizationModel':字符串字段(),
    'maxTokens':整数字段(),
    'compactionRetries':整数字段(),
    'maxOverflowRetries':整数字段(),
}

配置={
    'thresholdRatio':数字字段(),
    'headroomTokens':整数字段(),
    'retainRatio':数字字段(),
    'retainTokens':整数字段(),
    'summarizationProvider':字符串字段(),
    'summarizationModel':字符串字段(),
    'maxTokens':整数字段(),
    'compactionRetries':整数字段(),
    'maxOverflowRetries':整数字段(),
    'modelPolicies':列表字段(模型政策模式),
    'auto':布尔字段(),
}

def 已路由目标(会话):
    '返回精确路由或 None'
    请求头=会话.请求头()
    配置值=请求头['config'] if 请求头 is not None and 'config' in 请求头 else None
    if 配置值 is None or len(配置值['provider'] if 'provider' in 配置值 and 配置值['provider'] is not None else '')==0 or len(配置值['model'] if 'model' in 配置值 and 配置值['model'] is not None else '')==0:
        return None
    return 路由目标(配置值['provider'],配置值['model'])

def 对话目标(智能体):
    '返回精确路由或 None'
    路由结果=已路由目标(智能体.session)
    if 路由结果 is not None:
        return 路由结果
    选项=智能体.options if 智能体.options is not None else {}
    提供方=选项['provider'] if 'provider' in 选项 else None
    模型=选项['model'] if 'model' in 选项 else None
    if 提供方 is None or len(提供方 or '')==0 or 模型 is None or len(模型 or '')==0:
        return None
    return 路由目标(提供方,模型)

class 基础压缩插件(压缩引擎):
    '轻量压缩后端：用 token 计量做压力、保留、被引用源事件与摘要收敛计价；summarize 为唯一子类定制钩子'
    依赖=['llm','tokenMeter','sessions']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '以 compaction 名安装，解析并冻结配置；auto 时挂自动监听'
        if 配置值 is None:
            配置值={}
        super().__init__(上下文)
        自身.配置=解析配置(配置值)
        自身.警告过的压力目标=set()
        if 自身.配置.自动:
            自身._登记自动压缩()

    def _登记自动压缩(自身):
        'compactIfNeeded 保持动态分发，以便子类覆盖在事件时生效'
        上下文=自身.ctx
        def 记结果(结果,触发):
            '信息级遮蔽节点与估算 token'
            区间=结果.被遮蔽区间
            遮蔽序号=结果.被遮蔽序号 if 结果.被遮蔽序号 is not None else []
            上下文.日志.信息(
                '压缩（'+触发+'）：遮蔽了 '+str(len(遮蔽序号))
                +' 个表面节点（seq '+str(区间.起点)+'-'+str(区间.终点)
                +'，约 '+str(结果.被遮蔽令牌)+' tokens）'
            )
        def 步进前(派发对象,载荷,下一步):
            '跑压力压缩后交给下一环。压缩失败不得打断回合'
            智能体=载荷['agent']
            try:
                结果=自身.按需压缩(智能体,'pressure')
                if 结果 is not None:
                    记结果(结果,'step pressure')
            except Exception as 错误:
                if isinstance(错误,目标压力配置错误):#同一目标的压力配置只警告一次
                    if 错误.targetKey in 自身.警告过的压力目标:
                        return 下一步()
                    自身.警告过的压力目标.add(错误.targetKey)
                消息=str(错误)
                上下文.日志.警告('step compaction failed: '+消息+'; continuing the turn')
            return 下一步()
        上下文.监听('agent/pre-step',步进前)
        def 状态监听(派发对象,载荷,*其余):
            '空闲则清溢出计数'
            智能体=载荷['agent']
            状态=载荷['status']
            if 状态=='idle':
                设置内部数据(智能体,'基础压缩.溢出重试',0)
        上下文.监听('agent/status',状态监听)
        def 会话事件(派发对象,会话,事件):
            '只看助手消息；成功响应清计数'
            if 事件['type']!='assistant/message':
                return
            智能体表=上下文.获取服务('agents',False)
            if 智能体表 is None:
                return
            智能体=智能体表.获取(会话.id)
            if 智能体 is None:
                return
            设置内部数据(智能体,'基础压缩.溢出重试',0)
        上下文.监听('session/event',会话事件)
        def 请求错误(派发对象,载荷,下一步):
            '溢出则尝试压缩并重试；否则原样交给下一环'
            #不是上下文溢出，或还没有已路由目标，就原样交给下一环
            智能体=载荷['agent']
            失败=载荷['failure']
            if 失败['code']!=上下文窗口溢出码:
                return 下一步()
            目标=已路由目标(智能体.session)
            if 目标 is None:
                return 下一步()
            政策=解析目标政策(自身.配置,目标)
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
                    上下文.日志.警告(
                        '上下文溢出压缩在耐久表面已有进展后失败：'+消息
                        +'；正从替换后的表面重试'
                    )
                    设置内部数据(智能体,'基础压缩.溢出重试',重试次数+1)
                    return {'kind':'retry'}
                取消文案='保留原来的请求错误'
                上下文.日志.警告('上下文溢出压缩失败：'+消息+'；'+取消文案)#没有耐久进展就保留原错误
                return 下一步()

            #表面没推进就放弃；否则记一次恢复并重试
            if 智能体.session.surface.replaceGeneration<=代数:
                return 下一步()
            if 结果 is not None:
                记结果(结果,'context overflow recovery')
            设置内部数据(智能体,'基础压缩.溢出重试',重试次数+1)
            return {'kind':'retry'}
        上下文.监听('agent/request-error',请求错误)

    def 摘要(自身,输入,智能体):
        '经 llm.stream 摘要重放对话区间；覆盖本钩子可换成模板或远程摘要器'
        目标=对话目标(智能体)
        if 目标 is None:
            配置值=自身.配置
        else:
            配置值=解析目标政策(自身.配置,目标)
        return 经语言模型摘要(自身.ctx,配置值,输入,智能体)

    def 按需压缩(自身,智能体,触发):
        '两种触发都为最近一次耐久已路由请求信封计价。没有可压缩区间时返回 None。配置失败直接抛出'
        #没有已路由目标就无法选政策；不认识的触发直接失败
        目标=已路由目标(智能体.session)
        if 目标 is None:
            return None
        政策=解析目标政策(自身.配置,目标)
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
            区间=选择可压缩区间(智能体.session,计量,0)#不保留尾，尽量缩
            if 区间 is None:
                return None
            return 自身.压缩区间(区间.起点,区间.终点,智能体)

        #压力路径先核对窗口和锁，低于阈值则不摘要
        模型信息=自身.ctx.llm.解析模型信息(目标.提供方,目标.模型)
        上下文容量=None if 模型信息 is None else 模型信息.上下文
        校验无活动压缩(智能体.session,'automatic pressure compaction')
        目标键=str(目标.提供方)+'/'+str(目标.模型)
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
        规格=解析压缩规格(政策,上下文容量.上下文窗口,预留)
        if 计量['totalTokens']<规格.阈值令牌:
            return None
        if 修剪 is not None:#已经超过阈值，才先做无模型修剪
            修剪.修剪会话(智能体.session)
            计量=计量器.测量(智能体.session)
        if 计量['totalTokens']<规格.阈值令牌:
            return None

        #次数含首次；低于阈值或次数用尽才离开
        最近结果=None
        尝试序号=0
        while True:
            if 尝试序号>规格.压缩重试:
                raise 基础压缩错误(
                    '压缩在 '+str(规格.压缩重试+1)
                    +' 次尝试后仍高于阈值（'+str(计量['totalTokens'])
                    +' 估算 token >= 阈值 '+str(规格.阈值令牌)+'）'
                )
            区间=选择可压缩区间(智能体.session,计量,规格.保留令牌)
            if 区间 is None:
                if 最近结果 is None:
                    return None
                raise 基础压缩错误(
                    '压缩在 '+str(规格.压缩重试+1)
                    +' 次尝试后仍高于阈值（'+str(计量['totalTokens'])
                    +' 估算 token >= 阈值 '+str(规格.阈值令牌)+'）'
                )
            最近结果=自身.压缩区间(区间.起点,区间.终点,智能体)
            计量=计量器.测量(智能体.session)
            if 计量['totalTokens']<规格.阈值令牌:
                return 最近结果
            尝试序号+=1

    def 压缩区间(自身,起点,终点,智能体):
        '返回成功的耐久压缩结果'
        return 压缩表面区间(
            自身.区间依赖(),
            智能体.session,
            起点,
            终点,
            智能体,
            压缩选项('current-turn','whole-surface'),#回合内，且整表面必须稳定
        )

    def 立即压缩(自身,智能体,来源命令标识=None):
        '没有可安全有用区间时为 None。空闲任务在调用线程里跑完'
        def 维护任务(智能体信号):
            '跑区间事务。调用方会传入一个参数，这里跑完为止'
            区间=选择可压缩区间(
                智能体.session,
                自身.ctx.tokenMeter.测量(智能体.session),
                0,#不强制保留尾
            )
            if 区间 is None:
                return None
            def 刷盘():
                '把会话写到耐久存储'
                return 自身.ctx.sessions.flush(智能体.session)
            选项=压缩选项(None,'selected-span',来源命令标识,刷盘)#None 表示回合之间的独立事务
            return 压缩表面区间(
                自身.区间依赖(),
                智能体.session,
                区间.起点,
                区间.终点,
                智能体,
                选项,
            ).成字典()
        try:
            return 智能体.执行维护(维护任务)
        except 手动压缩错误:
            raise
        except Exception as 错误:
            raise 压缩正忙(
                '手动压缩要求智能体空闲，且没有即将唤醒的排队工作',
                错误,
            ) from 错误

    def 区间依赖(自身):
        '返回压缩表面区间的注入容器：计量器、摘要钩子、失败恢复'
        def 摘要钩子(输入,所有者):
            '转给自身.摘要'
            return 自身.摘要(输入,所有者)#子类覆盖摘要时从这里生效
        def 无法恢复(*位置参数):
            '瀑布落到内建则无法恢复'
            return False
        def 恢复(错误,智能体,源事件序号):
            '把摘要失败交给 compaction/summary-error 瀑布'
            载荷={'session':智能体.session,'sourceEventSeqs':源事件序号,'error':错误}
            return 自身.ctx.链式拦截('compaction/summary-error',载荷,无法恢复)
        return 区间依赖(自身.ctx.tokenMeter,摘要钩子,恢复)

default=基础压缩插件#框架默认导出