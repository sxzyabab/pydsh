'智能体循环服务：配置启动、构造、发表、恢复与拆除'
from __future__ import annotations
lazy import uuid,threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ...依赖.工具 import 获取内部数据,聚合错误#获取内部数据读的是事件总线内部成员
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...模型后端.llm import 异常工具
lazy from ...模型后端.llm import 调用配置工具
lazy from ...配置.配置 import 设置命名空间工具,设置段工具,设置段钩子
lazy from ..会话 import 会话标识,会话准备,轮次修复工具,会话事件
lazy from ...会话.会话持久化 import 会话持久化未找到错误
lazy from .驱动器 import 循环智能体
lazy from .收件箱 import 收件箱投影
lazy from .异常 import 循环错误
lazy from .轮次边界 import 轮次边界投影
lazy from .配置校验 import 配置校验工具
lazy from .默认值 import 默认最大并行工具调用
lazy from .工厂 import 工厂所有权,已解析配置,已发表句柄,已准备智能体
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..会话 import 会话,会话准备
    from .驱动器 import 循环智能体

__all__=['智能体循环','智能体循环设置命名空间','智能体循环设置','智能体循环配置','配置智能体身份键']

生成UUID=uuid.uuid4
配置智能体身份键='configuredAgentIdentities'#启动器身份表键
智能体循环设置命名空间=设置命名空间工具.设置命名空间('agent-loop')
class 智能体循环设置(BaseModel):
    '智能体循环设置段：并行上限可以运行中改'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    并行上限:int=Field(
        默认最大并行工具调用,alias='maxParallelToolCalls',ge=1,description='同时最多几个工具调用')


class 配置智能体(BaseModel):
    '一条按配置启动的智能体。id 是配置条目的标签，不是会话 id'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    标识:str=Field(alias='id',min_length=1,description='配置条目的标签')
    会话标识:str|None=Field(None,alias='sessionId',min_length=1,description='要收养的会话')
    提供方:str|None=Field(None,alias='provider',description='模型提供方')
    模型:str|None=Field(None,alias='model',description='模型名')
    推理力度:str|None=Field(None,alias='reasoningEffort',min_length=1,description='推理力度')
    最大令牌:int|None=Field(None,alias='maxTokens',ge=1,description='生成上限')
    工作目录:str|None=Field(None,alias='cwd',description='工作目录')
    恢复会话标识:str|None=Field(None,alias='resumeSessionId',description='要恢复的会话')


class 智能体循环配置(BaseModel):
    '插件配置：并行上限与按配置启动的智能体列表。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    并行上限:int=Field(
        默认最大并行工具调用,alias='maxParallelToolCalls',ge=1,description='同时最多几个工具调用')
    智能体列表:tuple[配置智能体,...]=Field(
        (),alias='agents',description='插件装载时按配置启动的智能体')

class 智能体循环(服务):
    '具体 Agent 工厂与驱动服务'
    依赖=['agents','sessions','llm','tools','systemPrompt','sessionProjections']
    def __init__(自身,上下文:上下文,配置:智能体循环配置):
        '插件装载时建工厂，并按配置启动智能体'
        # 先注册服务，并行上限交给可更换的设置源
        super().__init__(上下文,'agentLoop')
        入口={'maxParallelToolCalls':配置.并行上限}
        def 读入口()->dict:
            '当前设置源'
            return 入口
        读取源=读入口
        def 读取上限()->int:
            '穿透读并行上限'
            return 读取源()['maxParallelToolCalls']
        def 校验(候选:dict):
            '校验新上限'
            配置校验工具.解析并行上限(候选['maxParallelToolCalls'] if 'maxParallelToolCalls' in 候选 else None)
        def 设源(当前:可调用):
            '切换设置源'
            nonlocal 读取源
            读取源=当前#之后的读取上限从这里取
        def 变更():
            '上限没有派生物'
            return
        条目列表=配置校验工具.叠启动器身份(
            [条目.model_dump(by_alias=True,exclude_none=True) for 条目 in 配置.智能体列表],
            上下文.获取服务(配置智能体身份键))
        自身.配置=已解析配置(条目列表,读取上限)
        设置段工具.安装设置段(上下文,智能体循环设置命名空间,智能体循环设置,入口,设置段钩子(设源,变更,校验))

        # 身份冲突在启动前拒绝，两份投影随工厂登记
        配置校验工具.校验配置智能体(自身.配置.智能体列表)
        上下文.sessionProjections.登记(轮次边界投影.定义)
        上下文.sessionProjections.登记(收件箱投影.定义)

        # 所有权账本、未追踪上下文，以及 fiber 拆除和工厂登记
        自身.所有权=工厂所有权(上下文.纤程)
        自身.运行时={'ctx':上下文}#Cordis 不追踪这个上下文，要自己留住
        def 拆除工厂()->可调用:
            'fiber 拆除时排空所有权'
            def 拆除():
                '排空所有权'
                return 自身.所有权.拆除()
            return 拆除
        上下文.副作用(拆除工厂,'agentLoop.transactions()')
        def 登记工厂()->object:
            '登记为本工厂'
            return 上下文.agents.设工厂(自身)
        上下文.副作用(登记工厂,'agentLoop.setFactory()')

        # 提示词变量在求值时从当前智能体读
        def 提供方变量(上下文:dict)->object|None:
            '提示词变量：提供方'
            智能体=上下文['agent'] if 'agent' in 上下文 else None
            if 智能体 is None:
                return None
            return 智能体.options['provider'] if 'provider' in 智能体.options else None
        def 模型变量(上下文:dict)->object|None:
            '提示词变量：模型'
            智能体=上下文['agent'] if 'agent' in 上下文 else None
            if 智能体 is None:
                return None
            return 智能体.options['model'] if 'model' in 智能体.options else None
        def 工作目录变量(上下文:dict)->object|None:
            '提示词变量：工作目录'
            智能体=上下文['agent'] if 'agent' in 上下文 else None
            if 智能体 is None:
                return None
            return 智能体.session.header['cwd'] if 智能体.session.header is not None and 'cwd' in 智能体.session.header else None
        上下文.systemPrompt.变量('provider',提供方变量)
        上下文.systemPrompt.变量('model',模型变量)
        上下文.systemPrompt.变量('cwd',工作目录变量)

        # 没有恢复号就创建；有则等 sessionPersistence 再注入
        for 条目 in 自身.配置.智能体列表:
            配置id=条目['id']
            会话号=条目['sessionId'] if 'sessionId' in 条目 else None
            工作目录=条目['cwd'] if 'cwd' in 条目 else None
            恢复号=条目['resumeSessionId'] if 'resumeSessionId' in 条目 else None
            选项={}
            if isinstance(条目,dict):
                for 字段名 in 条目:
                    if 字段名 not in ('id','sessionId','cwd','resumeSessionId'):
                        选项[字段名]=条目[字段名]
            会话元数据={} if 工作目录 is None else {'cwd':工作目录}
            if 恢复号 is None or 恢复号=='':
                配置标识=会话号 if 会话号 is not None else 会话标识(f'{配置id}-session-{生成UUID()}')#没有会话号时用配置 id 加随机后缀现编
                持久化=None if 会话号 is None else 上下文.获取服务('sessionPersistence')#没有精确会话号就不找持久化
                try:
                    if 持久化 is None:
                        自身.创建(配置标识,选项,会话元数据)
                    else:
                        自身.恢复或首次创建(上下文,持久化,配置标识,选项,会话元数据)
                except BaseException as 错误:
                    自身.报告配置启动失败(配置id,'restore',配置标识,错误)#启动失败只报告，配置循环继续
                continue
            def 恢复副作用(标签:str=配置id,恢复会话号:str=恢复号,循环选项:dict=选项)->object:
                '恢复路径：等 sessionPersistence 再注入'
                def 子回调(子上下文:上下文,*位置参数:object):
                    '经显式句柄恢复'
                    try:
                        自身.经持久化恢复(上下文,子上下文.sessionPersistence,{
                            'resumeSessionId':恢复会话号,
                            'agentOptions':循环选项,
                        })
                    except BaseException as 错误:
                        自身.报告配置启动失败(标签,'resume',恢复会话号,错误)#失败只报告，不打断其余配置项
                纤程=上下文.依赖启动(['sessionPersistence'],子回调)
                return 纤程.拆除#Cordis 副作用返回拆除器，卸掉即停止注入
            上下文.副作用(恢复副作用,f'agentLoop.resume({配置id})')

    def 报告配置启动失败(自身,配置id:str,动作:str,会话号:str,错误:object):
        '向身份绑定的消费方报告一次被收住的声明式启动失败'
        if not 自身.所有权.是否活动():
            return#工厂已拆除就不再发这条失败
        自身.ctx.日志.警告(f'智能体 "{配置id}": 配置驱动的 {动作} 会话 "{会话号}" 失败: {异常工具.错误链(错误)}')
        参数=['agent-loop/config-start-failed',{'sessionId':会话号,'error':错误}]
        事件总线=获取内部数据(自身.ctx,'属性链')['事件']#不经壳，读上下文内部的事件总线
        for 回调 in 获取内部数据(事件总线,'解析监听器')(事件总线,'emit',参数):
            try:
                回调(*参数)#监听器在翻译后已是同步调用
            except BaseException as 监听错误:
                自身.ctx.日志.警告(f'智能体 "{配置id}": config-start-failed 监听器抛错: {异常工具.错误链(监听错误)}')

    def 恢复或首次创建(自身,所有者上下文:上下文,持久化:object,会话号:str,智能体选项:dict,会话元数据:dict):
        '再挂载时恢复已物化的精确配置身份，或在首次使用时创建它'
        if not 自身.所有权.是否活动():
            return
        自身.等待同身份腾出(所有者上下文,会话号)
        if not 自身.所有权.是否活动():
            return#等待期间工厂可能已经拆除
        try:
            自身.经持久化恢复(所有者上下文,持久化,{
                'resumeSessionId':会话号,
                'agentOptions':智能体选项,
            })
        except BaseException as 错误:
            if not 自身.所有权.是否活动():
                return#恢复抛错时工厂已拆除就停
            if not isinstance(错误,会话持久化未找到错误):
                raise
            自身.创建(会话号,智能体选项,会话元数据)#未找到这条身份时改作首次创建

    def 等待同身份腾出(自身,所有者上下文:上下文,会话号:str):
        '等到同 id 的智能体和会话都离开注册表。工厂已拆除则不再等'
        def 已空()->bool:
            '两边都没有这个 id'
            return 所有者上下文.agents.获取(会话号) is None and 所有者上下文.sessions.获取(会话号) is None
        if 已空():
            return
        腾出=threading.Event()
        def 检查(*位置参数:object):
            '已经空了就放开等待'
            if 已空():
                腾出.set()
        卸智能体=所有者上下文.监听('agent/disposed',检查)
        卸会话=所有者上下文.监听('session/disposed',检查)
        try:
            检查()#监听装上之前可能已经空了
            while not 腾出.is_set():
                if not 自身.所有权.是否活动():
                    return
                腾出.wait(0.05)#超时返回才能看见工厂已拆除
        finally:
            卸智能体()
            卸会话()

    def 准备(自身,所有者上下文:上下文,标识:str,选项:dict,会话:会话,调用方信号:object=None,写句柄:object=None,父智能体:object=None)->已准备智能体:
        '为一个新 Agent 构造驱动、作用域和一次记忆化反向拆除'
        # 选项、所有者纤程、工厂三者都活动才继续
        配置校验工具.断言智能体选项(选项)
        所有者上下文.纤程.断言活动()
        if not 自身.所有权.是否活动():
            raise 循环错误('智能体循环尚未激活')
        循环上下文=自身.运行时['ctx']#运行时里留的是未被 Cordis 追踪的上下文

        # 拆除闭包的槽。发表前就登记，失败也能被工厂排空
        已铸驱动=None
        会话脱离器=None
        智能体脱离器=None
        已拆除=False
        正在发表=False
        已请求推迟=False#发表过程中进来的拆除要等发表返回
        取消跟随=None
        忘掉登记=None
        def 拆除(所有者触发:bool=False):
            '反向拆除，只拆一次。正在发表则等发表返回后再拆'
            nonlocal 已拆除,已请求推迟
            if 已拆除:
                return
            if 正在发表:
                已请求推迟=True
                return
            已拆除=True

            # 停驱动、关写句柄。单步失败先记下，其余继续拆
            失败列表=[]
            驱动=已铸驱动
            if 驱动 is not None:
                try:
                    驱动.等到空闲()
                    驱动.作用域.拆除()
                except BaseException as 错误:
                    失败列表.append(错误)
            try:
                if 写句柄 is not None:
                    写句柄.关闭()#关闭会耐久排空并放开写所有权
            except BaseException as 错误:
                失败列表.append(错误)

            # 离开两个注册表。离开失败单独抛，不并进上面的失败列表
            离开错误=None
            try:
                if 智能体脱离器 is not None:
                    智能体脱离器()
                if 会话脱离器 is not None:
                    会话脱离器()
            except BaseException as 错误:
                离开错误=错误
            finally:
                if 忘掉登记 is not None:
                    忘掉登记()
                if (not 所有者触发) and 取消跟随 is not None:
                    取消跟随()#所有者自己触发时不能再卸，否则拆除重入

            # 离开失败优先；其余失败一条原样抛，多条合成聚合错误
            if 离开错误 is not None:
                raise 离开错误
            if len(失败列表)==1:
                raise 失败列表[0]
            if len(失败列表)>1:
                raise 聚合错误(失败列表,f'智能体 "{标识}" 拆除失败')
        忘掉登记=自身.所有权.跟踪(拆除)
        try:
            def 所有者生命周期()->可调用:
                '所有者拆除拥有同一静默边界'
                def 执行所有者拆除():
                    '所有者拆除。重入由 拆除 自己挡，这里不再判一次'
                    return 拆除(True)
                return 执行所有者拆除
            取消跟随=所有者上下文.副作用(所有者生命周期,f'agentLoop.lifecycle({标识})')
        except BaseException as 错误:
            忘掉登记()
            raise 错误

        # 铸驱动并给出发表口；失败则反向拆除，原错误继续抛
        try:
            驱动=循环智能体(循环上下文,标识,选项,会话)
            已铸驱动=驱动
            def 发表(来源:str)->已发表句柄:
                '进入注册表并宣布'
                nonlocal 正在发表,会话脱离器,智能体脱离器
                正在发表=True#为真时外来拆除只记下，等本函数返回
                try:
                    会话脱离器=驱动.ctx.sessions.进入(会话)
                    智能体脱离器=循环上下文.agents.进入(驱动,父智能体)#父智能体只认调用方传入的那一个
                    驱动.ctx.sessions.宣布(会话)
                    循环上下文.agents.宣布(驱动,来源)
                    return 已发表句柄(驱动,拆除)
                finally:
                    正在发表=False
                    if 已请求推迟:
                        拆除()#发表期间积下的拆除在返回前补上
            return 已准备智能体(驱动,发表,拆除)
        except BaseException as 错误:
            try:
                拆除()
            except BaseException as 回滚错误:
                自身.ctx.日志.警告(f'智能体 "{标识}": 回滚拆除失败: {异常工具.错误链(回滚错误)}')#设置失败才是主因，回滚失败只记日志
            raise 错误

    def 创建(自身,标识:str,选项:dict|None=None,会话元数据:dict|None=None)->循环智能体:
        '在调用方供给的单一身份下创建 Agent 与会话，由访问纤程拥有'
        if 选项 is None:
            选项={}
        if 会话元数据 is None:
            会话元数据={}
        准备=会话准备.创建(自身.运行时['ctx'].sessions.准备(标识,{'meta':会话元数据}))
        try:
            持久游标=自身.创建已存会话(准备.会话)
            try:
                准备好的智能体=自身.准备(自身.ctx,标识,选项,准备.会话,None,持久游标['handle'] if 持久游标 is not None else None)
            except BaseException:
                if 持久游标 is not None:
                    try:
                        持久游标['handle'].关闭()#准备没接住写句柄时在这里关
                    except OSError as 关闭错误:
                        自身.ctx.日志.警告(f'智能体 "{标识}": 关闭残留句柄失败: {异常工具.错误链(关闭错误)}')
                raise
            def 初始化()->已发表句柄:
                '刷新未存后缀并发表'
                自身.追加未存后缀(持久游标,准备.会话)
                return 准备好的智能体.发表('startup')#来源标记不译
            return 自身.初始化智能体(准备好的智能体,初始化).智能体
        finally:
            准备.拆除()#成败都释放准备句柄

    def 创建已存会话(自身,会话:会话,信号:object=None)->dict|None:
        '当持久化已挂载时取得新鲜会话的写所有权'
        持久化=自身.运行时['ctx'].获取服务('sessionPersistence')
        if 持久化 is None:
            return None
        选项={'inheritedEventCount':会话.inheritedEventCount}
        if 信号 is not None:
            选项['signal']=信号
        写句柄=持久化.创建(会话.header,选项)
        return {'handle':写句柄,'storedCount':0}#新建会话还没有已存事件

    def 创建智能体(自身,所有者上下文:上下文,选项:dict)->已发表句柄:
        '在调用方供给的会话 id 上创建被拥有的 Agent'
        准备选项={}
        种子=选项['seed'] if 'seed' in 选项 else None
        if 种子 is not None:
            准备选项['seed']=种子
        会话元数据=选项['meta'] if 'meta' in 选项 else None
        if 会话元数据 is not None:
            准备选项['meta']=会话元数据
        if 'inheritedEventCount' in 选项:
            准备选项['inheritedEventCount']=选项['inheritedEventCount']
        准备=会话准备.创建(自身.运行时['ctx'].sessions.准备(选项['sessionId'],准备选项))
        调用方信号=选项['signal'] if 'signal' in 选项 else None
        try:
            持久游标=自身.创建已存会话(准备.会话,调用方信号)
            return 自身.设置并发表(
                所有者上下文,
                选项['sessionId'],
                准备,
                选项['agentOptions'] if 'agentOptions' in 选项 and 选项['agentOptions'] is not None else {},
                选项['setup'] if 'setup' in 选项 else None,
                调用方信号,
                'startup',#来源标记不译
                持久游标,
                选项['parentAgent'] if 'parentAgent' in 选项 else None,
            )
        except BaseException:
            准备.拆除()#设置并发表没接住时，准备句柄还在这里
            raise

    def 初始化智能体(自身,准备好的智能体:已准备智能体,初始化:可调用)->已发表句柄:
        '在维护窗口内跑初始化。失败则拆除，并保留设置失败为主因'
        def 维护任务()->已发表句柄:
            '维护窗口内初始化'
            return 初始化()
        try:
            return 准备好的智能体.智能体.执行维护(维护任务)
        except BaseException as 错误:
            try:
                准备好的智能体.拆除()
            except BaseException as 回滚错误:
                自身.ctx.日志.警告(f'智能体: 回滚拆除失败: {异常工具.错误链(回滚错误)}')
            raise 错误

    def 设置并发表(自身,所有者上下文:上下文,标识:str,准备:会话准备,智能体选项:dict,设置:可调用|None,信号:object,来源:str,持久游标:dict|None=None,父智能体:object=None)->已发表句柄:
        '在已获取的 Session 周围准备一个 Agent，跑设置，再发表它'
        写句柄=持久游标['handle'] if 持久游标 is not None and 'handle' in 持久游标 else None
        会话=准备.会话
        try:
            准备好的智能体=自身.准备(所有者上下文,标识,智能体选项,会话,信号,写句柄,父智能体)
        except BaseException:
            if 写句柄 is not None:
                try:
                    写句柄.关闭()#准备没接住写句柄时在这里关
                except OSError as 关闭错误:
                    自身.ctx.日志.警告(f'智能体 "{标识}": 关闭残留句柄失败: {异常工具.错误链(关闭错误)}')
            准备.拆除()#准备抛错时下面的 finally 还没装上
            raise
        def 初始化()->已发表句柄:
            '跑设置、刷新后缀并发表'
            if 设置 is not None:
                设置提交=设置(准备好的智能体.智能体.ctx,准备好的智能体.智能体)#两个参数是上下文和智能体，不能合成一个
            else:
                设置提交=None
            if 设置提交 is not None:
                设置提交.提交()#发表后就不能再改这批事件
            自身.追加未存后缀(持久游标,会话)#准备过程可能又写出事件，发表前要补进耐久日志
            return 准备好的智能体.发表(来源)
        try:
            return 自身.初始化智能体(准备好的智能体,初始化)
        finally:
            准备.拆除()

    def 追加未存后缀(自身,持久游标:dict|None,会话:会话):
        '耐久存储自上次已存游标以来追加的会话事件'
        if 持久游标 is None:
            return
        游标=持久游标['storedCount']
        后缀=list(会话.snapshotEvents(游标))
        if len(后缀)>0:
            [事件.转字典() for 事件 in 后缀] >> 持久游标['handle']
        持久游标['storedCount']=游标+len(后缀)#按这次写出的条数推进，不靠追加的返回值

    def 恢复(自身,所有者上下文:上下文,选项:dict)->已发表句柄:
        '从已配置的持久化服务恢复一个被拥有的 Agent'
        持久化=自身.运行时['ctx'].获取服务('sessionPersistence')
        if 持久化 is None:
            raise 循环错误('无法恢复：会话持久化尚未配置（请加载 dsh-session-persistence 后端）')#包名不译
        return 自身.经持久化恢复(所有者上下文,持久化,选项)

    def 经持久化恢复(自身,所有者上下文:上下文,持久化:object,选项:dict)->已发表句柄:
        '冷读已有日志后再发表。parentAgent 原样留下'
        标识=选项['resumeSessionId']
        准备=None
        写句柄=None
        def 清理残留():
            '拆除准备，关闭尚未移交的写句柄'
            if 准备 is not None:
                准备.拆除()#设置并发表已接管则这次拆除应为空操作
            if 写句柄 is not None:
                try:
                    写句柄.关闭()
                except OSError as 关闭错误:
                    自身.ctx.日志.警告(f'智能体 "{标识}": 关闭残留句柄失败: {异常工具.错误链(关闭错误)}')
        try:
            # 取得写所有权后冷读整段日志
            写句柄=持久化.打开(标识,'write',None)
            冷读=写句柄.读取事件切片(0,None,None)
            持久事件=[会话事件.从原始(记录) for 记录 in 冷读['events']]
            关闭列表=list(轮次修复工具.中断轮次关闭器(持久事件))

            # 中断中的轮次先补关闭器，再连同冷读状态交给准备
            if len(关闭列表)>0:
                [事件.转字典() for 事件 in 关闭列表] >> 写句柄
            种子=持久事件+关闭列表
            准备=会话准备.创建(自身.运行时['ctx'].sessions.准备(标识,{
                'seed':种子,
                'meta':调用配置工具.结构化克隆(写句柄.header),
                'inheritedEventCount':写句柄.inheritedEventCount,
                'eventState':冷读['eventState'],
            }))
            持久游标={'handle':写句柄,'storedCount':len(持久事件)+len(关闭列表)}
            自身.追加未存后缀(持久游标,准备.会话)#准备过程可能又写出事件，发表前要补进耐久日志

            # 加载之后所有者或工厂已不活动就停。句柄交给设置并发表
            所有者上下文.纤程.断言活动()
            if not 自身.所有权.是否活动():
                raise 循环错误('智能体循环尚未激活')
            写句柄=None#finally 不再关闭，所有权已经移交
            return 自身.设置并发表(
                所有者上下文,
                标识,
                准备,
                选项['agentOptions'] if 'agentOptions' in 选项 and 选项['agentOptions'] is not None else {},
                选项['setup'] if 'setup' in 选项 else None,
                None,#不转发调用方取消
                'resume',#来源标记不译
                持久游标,
                选项['parentAgent'] if 'parentAgent' in 选项 else None,
            )
        finally:
            清理残留()

智能体循环.Config=智能体循环配置#Cordis Config 槽
