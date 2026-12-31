'''驱动器：一个会话的轮次与步骤调度。

活动落定用 Future 交接，不自己用事件加字典当盒子。
'''
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from concurrent.futures import Future
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import 语言模型错误,无适配器
lazy from ...模型后端.llm import (
    消息工具,
    调用配置工具,
    错误结束,
    中止结束,
    达到令牌上限,
)
lazy from ...依赖.工具 import 聚合错误,去掉壳
lazy from ..作用域 import 作用域
lazy from ..会话 import 请求头工具
lazy from ..系统提示词 import 提示词渲染工具
lazy from ..智能体 import 派发器,派发工具,下一轮,下一步
lazy from .收件箱 import 循环收件箱
lazy from .提示与上下文投影 import 运行时上下文投影,系统提示投影
lazy from .工具调用 import 工具调用调度器
lazy from .助手流 import 助手流尝试
lazy from .异常 import 循环错误
lazy from .边界 import 步骤位置,步骤坐标,请求准备
lazy from .边界 import 轮次已完成,轮次达到令牌上限
lazy from .边界 import 空闲阶段,运行阶段,维护阶段,轮次收尾,轮次边界,轮次执行
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..会话 import 会话

__all__=['循环智能体']

class 循环智能体:
    '驱动一个会话穿过轮次与步骤边界'
    def __init__(自身,循环上下文:上下文,标识:str,选项:dict,会话:会话):
        '构造驱动器'
        自身.循环上下文=循环上下文
        自身.id=标识
        自身.options=选项
        自身.session=会话
        自身.派发=派发器(循环上下文,自身)
        自身.作用域=作用域.创建(循环上下文,自身)
        自身.ctx=自身.作用域.上下文#作用域上下文，不在此挂 agent
        自身.inbox=循环收件箱(自身.ctx.sessionProjections,会话,自身.派发)
        边界=循环上下文.sessionProjections.状态(会话,'turnBoundary')
        上次轮次=边界['lastTurn'] if 边界 is not None and 'lastTurn' in 边界 else 0
        自身.阶段=空闲阶段(上次轮次)
        自身.活动落定=Future()#空闲时没有活动在途
        自身.活动落定.set_result(None)
        自身.请求头已记=False
        自身.请求表面代数=会话.surface.contentGeneration
        自身.助手流修订号=0
        自身.助手尝试计数=0
        自身.运行时上下文=运行时上下文投影(自身.ctx,会话)
        自身.系统提示=系统提示投影(会话)

    @property
    def 状态(自身)->str:
        '公开状态。维护窗口对外也是空闲'
        return 'running' if isinstance(自身.阶段,运行阶段) else 'idle'

    @property
    def 上次轮次(自身)->int:
        '最近一次关闭的轮次号'
        return 自身.阶段.轮次 if isinstance(自身.阶段,运行阶段) else 自身.阶段.上次轮次

    def 设阶段(自身,下一:object):
        '提交一个阶段并发表其对外可见的状态变迁'
        先前=自身.状态
        自身.阶段=下一
        状态=自身.状态
        if 状态!=先前:
            自身.派发.发出('agent/status',{'status':状态})

    def 投递(自身,消息:object,目标:str,唤醒:bool):
        '投递一条待处理消息'
        自身.inbox[目标].追加(消息)
        if 唤醒:
            自身.叫醒驱动器()

    def 后续(自身,输入:object):
        '排到下一轮'
        自身.投递(输入,下一轮,True)

    def 转向(自身,输入:object):
        '排到下一步'
        自身.投递(输入,下一步,True)

    def 注入(自身,输入:object):
        '注入上下文，不唤醒驱动器'
        自身.投递(输入,下一步,False)

    def 执行维护(自身,任务:可调用)->object:
        '从空闲阶段在调用线程执行一次非轮次维护；成功返回任务的返回值，失败原样抛出'
        if not isinstance(自身.阶段,空闲阶段):
            raise 循环错误(f'智能体 "{自身.id}" 已有活动工作，不能进入维护')
        落定=Future()#其他线程可等的活动落定，不是返回值
        维护=维护阶段(自身.阶段.上次轮次)
        自身.设阶段(维护)
        自身.活动落定=落定
        try:
            任务结果=任务()
        except BaseException as 捕获:
            自身.设阶段(空闲阶段(维护.上次轮次))
            if 维护.唤醒已闩 and 自身.inbox.有待处理:
                自身.叫醒驱动器()
            落定.set_exception(捕获)
            raise
        自身.设阶段(空闲阶段(维护.上次轮次))
        if 维护.唤醒已闩 and 自身.inbox.有待处理:
            自身.叫醒驱动器()
        落定.set_result(None)
        return 任务结果

    def 叫醒驱动器(自身):
        '启动一个驱动器，或在维护期间闩住唤醒'
        if isinstance(自身.阶段,维护阶段):
            自身.阶段.唤醒已闩=True
            return
        if isinstance(自身.阶段,运行阶段):
            return
        驱动器=Future()
        自身.活动落定=驱动器
        自身.设阶段(运行阶段(自身.阶段.上次轮次))
        循环上下文=自身.循环上下文
        def 执行驱动():
            '在工作线程带发起者启动驱动循环，落定后交回结局'
            try:
                循环上下文.agents.带发起方(自身,自身.驱动循环)
            except BaseException as 错误:
                驱动器.set_exception(错误)
                return
            驱动器.set_result(None)
        threading.Thread(target=执行驱动,daemon=True,name='智能体驱动').start()

    def 等到空闲(自身):
        '阻塞到当前活动落定；中间被替换就继续等。盒子里的异常原样抛出'
        while True:
            活动=自身.活动落定
            活动.result()
            if 活动 is 自身.活动落定:
                return None

    def 抛错误(自身,错误:object):
        '在在线边界报告一次失败，再保留它供驱动器收住'
        阶段=自身.阶段
        轮次=阶段.轮次 if isinstance(阶段,运行阶段) else 阶段.上次轮次
        步骤=阶段.步骤 if isinstance(阶段,运行阶段) else 0
        自身.派发.发出('agent/error',{'turn':轮次,'step':步骤,'error':错误})
        raise 错误

    def 驱动循环(自身):
        '驱动循环。已报告的失败与取消在此收住，不再向外抛'
        智能体注册表=自身.循环上下文.agents

        def 退出驱动():
            '仍在运行阶段则回到空闲，有闩且有工作则再叫醒'
            if not isinstance(自身.阶段,运行阶段):
                return
            轮次=自身.阶段.轮次
            有闩=自身.阶段.唤醒已闩
            自身.设阶段(空闲阶段(轮次))
            if 有闩 and 自身.inbox.有待处理:
                自身.叫醒驱动器()

        def 跑一轮():
            '跑一轮；还有后续就在发起方里继续下一轮，否则退出驱动'
            try:
                还有后续=自身.轮次()
            except BaseException:#已报告的失败与取消在驱动器边界收住
                退出驱动()
                return
            if not 还有后续:
                退出驱动()
                return
            try:
                智能体注册表.带发起方(自身,跑一轮)
            except BaseException:#发起方已拆除时无法续跑
                退出驱动()
        try:
            跑一轮()#首轮由叫醒驱动器的发起方上下文承载
        except BaseException:
            退出驱动()#退出过程自己的失败交给驱动线程

    def 预步骤(自身,目标:object,位置:步骤坐标)->dict:
        '组装提示并领取本步输入。返回进入决定或拒绝'
        if not isinstance(自身.阶段,运行阶段):
            raise 循环错误(f'智能体 "{自身.id}"：预步骤不在运行阶段')
        领取批次=自身.inbox.领取(目标,位置.轮次)
        组装=自身.循环上下文.systemPrompt.组装(派发工具.为组装构建上下文(自身))
        段落列表=提示词渲染工具.渲染上下文章节(组装)
        快照=自身.运行时上下文.投影(提示词渲染工具.拼接上下文章节(段落列表),段落列表)
        def 默认进入(*_位置参数:object)->dict:
            '瀑布内建进入'
            消息列表=领取批次 if 快照 is None else list(领取批次)+[快照]
            return {'kind':'enter','messages':消息列表}
        决定=自身.派发.瀑布('agent/pre-step',{
            'messages':领取批次,
            **位置.转字典(),
        },默认进入)
        if 决定['kind']=='reject':
            return 决定
        带组装=dict(决定)
        带组装['assembly']=组装#步内不再组装一遍
        return 带组装

    def 工具是否变(自身,工具列表:object)->bool:
        '组装工具模式是否与已记请求头不同'
        基线=自身.session.请求头()
        if 基线 is None:
            return False
        工具=list(工具列表) if 工具列表 is not None else []
        return not 请求头工具.请求头是否相等(基线,请求头工具.归一请求头({**基线,'tools':工具}))

    def 轮次(自身)->bool:
        '跑一轮。返回是否还有后续轮次'
        if not isinstance(自身.阶段,运行阶段):
            自身.抛错误(循环错误(f'智能体 "{自身.id}" 在没有驱动器预留的情况下要开轮次'))
        阶段=自身.阶段
        轮次号=阶段.轮次+1
        收尾=轮次收尾()
        本步=步骤位置()
        执行=轮次执行(自身,轮次号,收尾,本步)
        try:
            with 轮次边界(自身,轮次号,收尾):
                阶段.轮次=轮次号
                执行.跑(下一轮)
        except BaseException as 错误:
            自身.抛错误(错误)
        return 收尾.取结局()

    def 一步(自身,决定:dict)->object|None:
        '跑一步：先投影系统提示与用户消息，再准备配置并派生请求。返回步骤结束原因，None 表示继续'
        if not isinstance(自身.阶段,运行阶段):
            raise 循环错误(f'智能体 "{自身.id}"：步骤不在运行阶段')
        阶段=自身.阶段
        轮次号=阶段.轮次
        步骤号=阶段.步骤
        组装=决定['assembly']
        渲染提示=提示词渲染工具.渲染提示词(组装)
        首尝试=True

        def 追加助手尝试(流:list)->int:
            '提交一条 assistant/attempt 并交回其序号'
            return 自身.session.追加('assistant/attempt',{'turn':轮次号,'step':步骤号,'stream':流}).序号

        def 下一修订()->int:
            '分配下一发出帧修订号'
            自身.助手流修订号+=1
            return 自身.助手流修订号

        # 每次请求先投影系统提示；首尝试再准入用户消息和运行时上下文
        while True:
            准备=自身.准备请求(轮次号,步骤号)
            配置=准备.配置
            准备好的调用=准备.已准备调用
            当前上下文=自身.循环上下文.systemPrompt.刷新上下文(组装,派发工具.为组装构建上下文(自身))
            上下文章节=提示词渲染工具.渲染上下文章节(当前上下文)
            上下文消息=自身.运行时上下文.投影(提示词渲染工具.拼接上下文章节(上下文章节),上下文章节)
            开系列=首尝试 and 'startsRequestSeries' in 决定 and 决定['startsRequestSeries'] is True
            工具更新=准备好的调用['toolUpdate'] if 准备好的调用 is not None and 'toolUpdate' in 准备好的调用 else None
            系统提示更新=(准备好的调用 is not None
                and 'systemPromptUpdate' in 准备好的调用
                and 准备好的调用['systemPromptUpdate']=='in-history')
            提交列表=自身.系统提示.投影(渲染提示,{
                'inHistory':系统提示更新,
                'startsSeries':开系列
                    or 自身.请求表面代数!=自身.session.surface.contentGeneration
                    or (工具更新 is None and 自身.工具是否变(组装['tools'] if 'tools' in 组装 else None)),
            })
            for 提交项 in 提交列表:
                自身.session.追加('system/message',{
                    'turn':轮次号,
                    'step':步骤号,
                    'message':提交项['message'],
                },提交项['intent'])
            已准入上下文=False
            if 首尝试:
                消息列表=决定['messages'] if 'messages' in 决定 and 决定['messages'] is not None else []
                for 消息 in 消息列表:
                    来源=消息['source'] if isinstance(消息,dict) and 'source' in 消息 else None
                    if isinstance(来源,dict) and 'kind' in 来源 and 来源['kind']=='runtime-context':
                        if 上下文消息 is not None and not 已准入上下文:
                            自身.session.追加('user/message',上下文消息,{'surfaceOp':'append'})
                            已准入上下文=True
                    else:
                        自身.session.追加('user/message',消息,{'surfaceOp':'append'})
            if 上下文消息 is not None and not 已准入上下文:
                自身.session.追加('user/message',上下文消息,{'surfaceOp':'append'})
            首尝试=False

            # 开流之后的失败先落定这次尝试，再把原错误抛出
            请求=自身.构建请求(配置,准备好的调用,组装['tools'] if 'tools' in 组装 else None,步骤坐标(轮次号,步骤号),开系列)
            自身.助手尝试计数+=1

            def 发出帧(流帧:dict):
                '派发瞬时助手流帧'
                自身.派发.发出('agent/assistant-stream',{'frame':流帧})

            在线=助手流尝试(自身.session.id,自身.助手尝试计数,下一修订,轮次号,步骤号,发出帧)
            def 落定尝试()->int:
                '提交本条尝试的耐久事件并交回其序号'
                return 追加助手尝试(在线.流)
            已开始=False
            try:
                if 准备好的调用 is not None:
                    模型流=准备好的调用['stream'](请求)
                else:
                    模型流=去掉壳(自身.循环上下文.llm).流式(请求)
                在线.开始()
                已开始=True
                for 流块 in 模型流:
                    在线.推入(流块)
            except BaseException as 错误:
                if not 已开始:
                    raise 错误
                try:
                    在线.落定('assistant/attempt',落定尝试)
                except BaseException as 落定错误:
                    raise 聚合错误([错误,落定错误],'助手流失败，且它的耐久落定被拒绝') from 错误
                raise 错误

            # 每次尝试结束都问瀑布要不要重试；失败与否都走同一条事件
            try:
                结束=在线.结束
                失败=isinstance(结束,错误结束) or isinstance(结束,中止结束)
                if 失败:#失败的尝试在监听器之前先落定，重试时才不会重复记
                    在线.落定('assistant/attempt',落定尝试)
                def 默认动作(*_位置参数:object)->object:
                    '默认不恢复'
                    return None
                载荷={
                    'turn':轮次号,
                    'step':步骤号,
                    'attemptId':在线.尝试标识,
                    'config':配置,
                    'reason':结束,
                    'retryPolicy':准备好的调用['retryPolicy'] if 准备好的调用 is not None and 'retryPolicy' in 准备好的调用 else None,
                }
                if 在线.用量 is not None:
                    载荷['usage']=在线.用量
                动作=自身.派发.瀑布('agent/request-finish',载荷,默认动作)
                if isinstance(动作,dict) and 动作.get('kind')=='retry':
                    if not 在线.已结束:
                        在线.落定('assistant/attempt',落定尝试)
                    重发前=动作.get('beforeResend')
                    if 重发前 is not None:
                        重发前()
                    continue
                if 失败:
                    失败事实=结束.转字典()
                    raise 语言模型错误(失败事实['message'],失败事实['code'],失败事实)
                来源={'provider':请求['provider'],'model':请求['model']}
                if 在线.回放状态 is not None:
                    来源['replayState']=在线.回放状态
                消息=消息工具.创建助手消息({'content':在线.块列表(),'source':来源})
                载荷={'turn':轮次号,'step':步骤号,'message':消息,'stream':在线.流}
                if 在线.用量 is not None:
                    载荷['usage']=在线.用量
                def 落定助手消息()->int:
                    '追加助手消息并交回其耐久序号'
                    return 自身.session.追加('assistant/message',载荷,{'surfaceOp':'append'}).序号
                在线.落定('assistant/message',落定助手消息)
                if isinstance(结束,达到令牌上限):
                    return 轮次达到令牌上限()
                工具调用列表=[调用块 for 调用块 in 消息['content'] if 调用块['type']=='tool-call']
                if len(工具调用列表)==0:
                    return 轮次已完成()
                def 接受上下文(上下文块:object):
                    '把结果上下文接到下一步收件箱'
                    自身.inbox[下一步].追加(上下文块)
                调度=工具调用调度器.执行(自身.循环上下文,轮次号,步骤号,工具调用列表,接受上下文)
                return 轮次已完成() if 调度.已收束 else None
            except BaseException as 错误:
                if not 在线.已结束:
                    在线.放弃()
                raise 错误

    def 准备请求(自身,轮次号:int,步骤号:int)->请求准备:
        '在准入模型可见输入前解析请求配置并绑定适配器'
        折叠头=自身.session.请求头()
        折叠配置=折叠头['config'] if 折叠头 is not None else None
        提供方=自身.options['provider'] if 'provider' in 自身.options and 自身.options['provider'] is not None else ''
        模型=自身.options['model'] if 'model' in 自身.options and 自身.options['model'] is not None else ''
        路由={'provider':提供方,'model':模型}
        适配器默认=折叠头['adapterDefaults'] if 折叠头 is not None and 'adapterDefaults' in 折叠头 else None
        适配器力度=适配器默认['reasoningEffort'] if 适配器默认 is not None and 'reasoningEffort' in 适配器默认 else None
        # 同路由且不是适配器默认值时，才从已折叠头恢复推理力度
        if (折叠配置 is not None
            and 折叠配置['provider']==路由['provider']
            and 折叠配置['model']==路由['model']
            and 适配器力度 is not True):
            折叠力度=折叠配置['reasoningEffort'] if 'reasoningEffort' in 折叠配置 else None
        else:
            折叠力度=None
        选项力度=自身.options['reasoningEffort'] if 'reasoningEffort' in 自身.options else None
        推理力度=折叠力度 if 选项力度 is None else 选项力度
        最大令牌=自身.options['maxTokens'] if 'maxTokens' in 自身.options else None
        # 请求头记过就用提议种子，否则用当前选项现编
        if 自身.请求头已记:
            种子=折叠头['config']
            if 'adapterDefaults' in 折叠头 and 折叠头['adapterDefaults'] is not None:
                默认=折叠头['adapterDefaults']
                种子=dict(种子)
                if 'reasoningEffort' in 默认 and 默认['reasoningEffort'] is True:
                    种子.pop('reasoningEffort',None)
                if 'maxTokens' in 默认 and 默认['maxTokens'] is True:
                    种子.pop('maxTokens',None)
        else:
            种子=dict(路由)
            if 推理力度 is not None:
                种子['reasoningEffort']=推理力度
            if 最大令牌 is not None:
                种子['maxTokens']=最大令牌
        种子配置=调用配置工具.结构化克隆(种子)
        def 默认配置(*_位置参数:object)->dict:
            '瀑布内建配置'
            return 种子配置
        # 瀑布改完配置后绑定适配器；没有适配器就留着提议
        提议配置=自身.派发.瀑布('agent/request',{'turn':轮次号,'step':步骤号},默认配置)
        提议提供方=提议配置['provider'] if 'provider' in 提议配置 else None
        提议模型=提议配置['model'] if 'model' in 提议配置 else None
        if 提议提供方 is None or 提议提供方=='' or 提议模型 is None or 提议模型=='':
            raise 循环错误(f'智能体 "{自身.id}" 没有提供方与模型：请设置 AgentOptions 的 provider 与 model，或在 agent/request 瀑布里同时给出')
        准备好的调用=None
        try:
            准备好的调用=去掉壳(自身.循环上下文.llm).准备调用(提议配置)
            配置=准备好的调用['config']
        except 无适配器:
            配置=提议配置
        return 请求准备(配置,准备好的调用)

    def 构建请求(自身,配置:dict,准备好的调用:object,工具列表:object,位置:步骤坐标,开系列:bool)->dict:
        '记录已解析信封，并从已准入表面派生冻结请求（提示不在 header）'
        会话=自身.session
        表面代数=会话.surface.contentGeneration
        头输入={'config':配置}
        if 准备好的调用 is not None:
            头输入['adapterDefaults']=准备好的调用['adapterDefaults']
        if 工具列表 is not None and len(工具列表)>0:
            头输入['tools']=工具列表
        规范头=请求头工具.归一请求头(头输入)
        基线=自身.session.请求头()
        开新系列=开系列 or 自身.请求表面代数!=表面代数
        头序号=None
        # 头没记过、变了、或要开新系列时才追加 request/header
        if not 自身.请求头已记:
            原因='initial' if 基线 is None else 'resume'
            载荷={'header':规范头,'reason':原因}
            if 开新系列:
                载荷['startsSeries']=True
            头序号=自身.session.追加('request/header',载荷).序号
            自身.请求头已记=True
        elif 基线 is None or not 请求头工具.请求头是否相等(基线,规范头):
            载荷={'header':规范头,'reason':'change'}
            if 开新系列:
                载荷['startsSeries']=True
            头序号=自身.session.追加('request/header',载荷).序号
        elif 开新系列:
            自身.session.追加('request/header',{'header':规范头,'reason':'series'})

        # 工具名单相对上一头有增减时，写一条开发者消息
        if 基线 is not None and 头序号 is not None:
            先前工具=基线['tools'] if 'tools' in 基线 else []
            先前名={工具['name'] for 工具 in 先前工具}
            当前工具=工具列表 if 工具列表 is not None else []
            当前名={工具['name'] for 工具 in 当前工具}
            内容=[]
            for 工具 in 当前工具:
                if 工具['name'] not in 先前名:
                    内容.append({'type':'tool-addition','toolName':工具['name']})
            for 工具 in 先前工具:
                if 工具['name'] not in 当前名:
                    内容.append({'type':'tool-removal','toolName':工具['name']})
            if len(内容)>0:
                开发者载荷={**位置.转字典(),'message':消息工具.创建开发者消息({'source':{'kind':'tool-registry'},'content':内容})}
                if any(内容块['type']=='tool-addition' for 内容块 in 内容):
                    开发者载荷['headerSeq']=头序号#追加必须点名本头
                会话.追加('developer/message',开发者载荷,{'surfaceOp':'append'})
        自身.请求表面代数=表面代数
        上下文窗口=None
        系统提示更新=None
        if 准备好的调用 is not None:
            上下文=准备好的调用['context'] if 'context' in 准备好的调用 else None
            上下文窗口=上下文['contextWindow'] if 上下文 is not None and 'contextWindow' in 上下文 else None
            系统提示更新=准备好的调用['systemPromptUpdate'] if 'systemPromptUpdate' in 准备好的调用 else None
        请求上下文={'provider':配置['provider'],'model':配置['model']}
        if 上下文窗口 is not None:
            请求上下文['contextWindow']=上下文窗口
        if 系统提示更新 is not None:
            请求上下文['systemPromptUpdate']=系统提示更新
        先前上下文=会话.请求上下文()
        先前提供方=先前上下文['provider'] if 先前上下文 is not None and 'provider' in 先前上下文 else None
        先前模型=先前上下文['model'] if 先前上下文 is not None and 'model' in 先前上下文 else None
        先前窗口=先前上下文['contextWindow'] if 先前上下文 is not None and 'contextWindow' in 先前上下文 else None
        先前更新=先前上下文['systemPromptUpdate'] if 先前上下文 is not None and 'systemPromptUpdate' in 先前上下文 else None
        现窗口=请求上下文['contextWindow'] if 'contextWindow' in 请求上下文 else None
        现更新=请求上下文['systemPromptUpdate'] if 'systemPromptUpdate' in 请求上下文 else None
        # 提供方、模型、窗口或系统提示更新变了才追加 request/context
        if (先前提供方!=请求上下文['provider'] or 先前模型!=请求上下文['model']
            or 先前窗口!=现窗口 or 先前更新!=现更新):
            会话.追加('request/context',请求上下文)
        边界消息=会话.派生消息()
        请求=dict(规范头['config'])
        请求['messages']=边界消息
        请求['toolHistory']=会话.工具历史()
        if 'tools' in 规范头 and 规范头['tools'] is not None:
            请求['tools']=规范头['tools']
        请求['sessionId']=自身.session.id
        return 调用配置工具.标记循环请求(请求)
