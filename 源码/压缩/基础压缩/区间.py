'表面保留选择，以及自动未结束回合与手动空闲会话压缩共用的已记入日志压缩事务'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import uuid#铸造压缩事务 id
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 替换
lazy from ..压缩 import (
    检查点来源工具,
    平衡缓存,
    压缩正忙,
    压缩历史已变,
    压缩摘要失败,
    压缩提交失败,
    压缩未能保存,
)
lazy from ...模型后端.llm import 消息工具
lazy from ...模型后端.llm import 异常工具
lazy from .异常 import 基础压缩错误,表面已变错误
if 仅类型检查:
    from ...内核.会话 import 会话,会话事件
    from ...模型后端.token计数器 import 令牌计量

@数据类(frozen=True)
class 压缩失败:
    '事务失败时留下的异常和阶段。阶段用来决定抛哪一种手动压缩错误'
    错误:Exception
    阶段:str

    def 抛手动错误(自身):
        '按阶段映射为手动压缩错误并抛出'
        match 自身.阶段:
            case 'commit':
                raise 压缩提交失败('手动压缩未能干净提交',自身.错误)
            case 'summary':
                if isinstance(自身.错误,表面已变错误):
                    raise 压缩历史已变('手动压缩期间，被压缩的历史已变化',自身.错误)
                raise 压缩摘要失败('手动压缩未能产出更小的摘要',自身.错误)
            case _:
                raise 基础压缩错误('压缩失败阶段无法识别：'+repr(自身.阶段))

@数据类(frozen=True)
class 闭区间:
    '表面 seq 闭区间。写进会话时再组回 start/end'
    起点:int
    终点:int

    def 转字典(自身)->dict:
        '会话事件里的原键，每次生成新字典'
        return {'start':自身.起点,'end':自身.终点}

    @classmethod
    def 选择可压缩区间(类,会话:会话,计量:object,保留令牌:int)->闭区间|None:
        '返回要压缩的闭区间位置 seq 范围，或 None；系统头永不进入区间'
        计价节点=计量.节点
        if len(计价节点)==0:
            return None
        表面节点=list(会话.surface.nodes)
        if 表面节点!=[计价项.序号 for 计价项 in 计价节点]:
            raise 基础压缩错误('compaction：token-meter 表面与当前会话表面不一致')
        首下标=0 if 表面工具.取系统头(会话,表面节点[0]) is None else 1
        累计=0#从尾累加 token
        保留起点下标=len(计价节点)
        for 下标 in range(len(计价节点)-1,-1,-1):
            累计+=计价节点[下标].令牌
            保留起点下标=下标
            if 累计>=保留令牌:#已够尾预算
                break
        if 保留起点下标<=首下标:#整段可压区都落在保留里
            return None
        while 保留起点下标>首下标:#向前让到工具配对平衡的切割
            if 平衡缓存.是否前切割平衡(会话,表面节点[保留起点下标]):
                break
            保留起点下标-=1
        if 保留起点下标<=首下标:#找不到平衡切割
            return None
        return 类(表面节点[首下标],表面节点[保留起点下标-1])

@数据类(frozen=True)
class 压缩入口:
    '从尾扫描得到的回合、未配对压缩和种子边界'
    未结束回合:int|None
    未配对压缩开始序号:int|None
    最近结束种子序号:int|None

    @classmethod
    def 扫描事件列表(类,事件列表:list)->压缩入口:
        '从尾扫描会话事件，取出尚未结束的回合、未配对压缩开始和最新种子边界'
        未结束回合=None
        回合状态已知=False
        未配对压缩开始序号=None
        压缩入口已知=False
        最近结束种子序号=None
        for 下标 in range(len(事件列表)-1,-1,-1):#从尾向前，先遇到的是最新一条
            事件=事件列表[下标]
            if 最近结束种子序号 is None and 事件.类型=='session/end-seed':
                最近结束种子序号=事件.序号
            if not 压缩入口已知:
                if 事件.类型=='compaction/start':
                    未配对压缩开始序号=事件.序号
                    压缩入口已知=True
                elif 事件.类型=='compaction/end':#先遇到 end，最近的 start 已经配对
                    压缩入口已知=True
            if not 回合状态已知:
                if 事件.类型=='turn/start':
                    未结束回合=事件.数据['turn']
                    回合状态已知=True
                elif 事件.类型=='turn/end':#先遇到 end，没有未结束回合
                    回合状态已知=True
            if 回合状态已知 and 压缩入口已知 and 最近结束种子序号 is not None:
                break
        return 类(未结束回合,未配对压缩开始序号,最近结束种子序号)

    def 校验未活动(自身,阶段:str):
        '压缩已在进行则抛压缩正忙'
        if 自身.未配对压缩开始序号 is None:
            return
        if 自身.最近结束种子序号 is not None and 自身.最近结束种子序号>自身.未配对压缩开始序号:#种子更晚则这条 start 已经过期
            return
        raise 压缩正忙(阶段+'：压缩已在进行；会话压缩锁已被占用')

    @classmethod
    def 校验会话无活动(类,会话:会话,阶段:str):
        '复核会话当前没有任何活动压缩'
        入口=类.扫描事件列表(会话.events)
        入口.校验未活动(阶段)

@数据类(frozen=True)
class 表面选择:
    '已校验表面区间。下标和被遮蔽 seq 一起留下'
    起点:int
    终点:int
    起点下标:int
    终点下标:int
    被遮蔽序号:tuple

    @classmethod
    def 校验(类,会话:会话,起点:int,终点:int)->表面选择:
        '校验请求的表面跨度并返回已校验选择'
        节点列表=list(会话.surface.nodes)
        try:
            起点下标=节点列表.index(起点)
        except ValueError:
            raise 基础压缩错误('compactRegion：起始 seq '+str(起点)+' 不在表面中')
        try:
            终点下标=节点列表.index(终点)
        except ValueError:
            raise 基础压缩错误('compactRegion：结束 seq '+str(终点)+' 不在表面中')
        if 起点下标>终点下标:
            raise 基础压缩错误(
                'compactRegion：起始 seq '+str(起点)+'（位置 '+str(起点下标)
                +'）在结束 seq '+str(终点)+'（位置 '+str(终点下标)+'）之后'
            )
        if not 平衡缓存.是否前切割平衡(会话,节点列表[起点下标]):
            raise 基础压缩错误('compactRegion：起始 seq '+str(起点)+' 不是平衡边界（会拆开一步的 tool-call/result 对）')
        if not 平衡缓存.是否后切割平衡(会话,节点列表[终点下标]):
            raise 基础压缩错误('compactRegion：结束 seq '+str(终点)+' 不是平衡边界（会拆开一步，或该步仍未结束）')
        return 类(起点,终点,起点下标,终点下标,tuple(节点列表[起点下标:终点下标+1]))

    def 截取节点(自身,节点列表:tuple|list)->tuple:
        '按已校验下标截取本跨度覆盖的计价节点'
        return tuple(节点列表[自身.起点下标:自身.终点下标+1])

@数据类(frozen=True)
class 摘要输入:
    '交给摘要钩子的重放前缀。没有工具模式时工具是 None'
    消息:tuple
    工具:tuple|None=None

    @classmethod
    def 从会话(类,会话:会话,被遮蔽序号列表:tuple)->摘要输入:
        '返回要浓缩的重放对话前缀；系统头经表面节点 0 派生，不在请求头 system'
        请求头=会话.请求头()
        事件列表=会话.events
        表面节点=list(会话.surface.nodes)
        系统消息=None
        if len(表面节点)>0:
            头事件=表面工具.取系统头(会话,表面节点[0])
            if 头事件 is not None:
                系统消息=会话.派生事件消息(头事件)
        区间消息=[]
        for 序号 in 被遮蔽序号列表:#这些 seq 都是合法日志下标
            消息=会话.派生事件消息(事件列表[序号])
            if 消息 is not None:
                区间消息.append(消息)
        if 系统消息 is not None:
            区间消息=[系统消息,*区间消息]
        工具=None
        if 请求头 is not None and 'tools' in 请求头 and 请求头['tools'] is not None:
            工具=tuple(请求头['tools'])
        return 类(tuple(区间消息),工具)

@数据类(frozen=True)
class 整表面稳定:
    '整个会话表面必须在摘要期间保持不变'

    def 校验(自身,依赖:区间依赖,会话:会话,准备:压缩准备|摘要帧):
        '整表面节点列表须与构建时快照深相等'
        当前=依赖.计量器.测量(会话)
        if 当前.节点!=准备.计量.节点:
            raise 表面已变错误('compaction：会话表面在摘要期间已变化')

@数据类(frozen=True)
class 所选跨度稳定:
    '只要求选定跨度维持为同一合法替换目标'

    def 校验(自身,依赖:区间依赖,会话:会话,准备:压缩准备|摘要帧):
        '在它之外新增的节点仍可见，且不使摘要失效'
        try:
            当前=表面选择.校验(会话,准备.起点,准备.终点)
        except 基础压缩错误 as 错误:
            表面错误=表面已变错误('compaction：选定区间不再是合法的替换目标')
            表面错误.__cause__=错误#Python 异常链
            raise 表面错误
        if 当前.被遮蔽序号!=准备.被遮蔽序号:
            raise 表面已变错误('compaction：选定区间在摘要期间已变化')
        计量=依赖.计量器.测量(会话)
        计量节点=计量.节点
        if 当前.截取节点(计量节点)!=准备.所选节点:
            raise 表面已变错误('compaction：选定区间在摘要期间被改写')

class 区间依赖:
    '计量器、摘要钩子和失败恢复'
    def __init__(自身,计量器:令牌计量,摘要:可调用,恢复:可调用):
        '记下压缩表面区间所需的依赖回调'
        自身.计量器=计量器
        自身.摘要=摘要
        自身.恢复=恢复

class 压缩选项:
    '一次表面压缩怎么括号、稳到哪、要不要刷盘。没给的命令和刷盘是 None'
    def __init__(自身,所有者:str|int|None,稳定:整表面稳定|所选跨度稳定,来源命令标识:str|None=None,刷盘:可调用|None=None,引用令牌:int=0):
        '记下一次压缩事务的所有者、稳定规则、来源命令、可选刷盘回调与引用预算'
        自身.所有者=所有者
        自身.稳定=稳定
        自身.来源命令标识=来源命令标识
        自身.刷盘=刷盘
        自身.引用令牌=引用令牌

    def 生命周期字典(自身,压缩事务标识:str,回合:int|None,错误:object|None=None)->dict:
        '压缩开始与结束事件的会话载荷；缺席的来源命令和错误不写入'
        结果={'compactionId':压缩事务标识,'turn':回合}
        if 自身.来源命令标识 is not None:
            结果['sourceCommandId']=自身.来源命令标识
        if 错误 is not None:
            结果['error']=错误
        return 结果

@数据类(frozen=True)
class 压缩准备:
    '摘要前快照。选择字段加上当时的计价和重放输入'
    起点:int
    终点:int
    起点下标:int
    终点下标:int
    被遮蔽序号:tuple
    计量:object
    所选节点:tuple
    被遮蔽令牌:int
    路由令牌:int
    输入:摘要输入

    @classmethod
    def 构建(类,依赖:区间依赖,会话:会话,选择:表面选择)->压缩准备:
        '从已校验选择取计价快照并核对选中节点未变'
        计量=依赖.计量器.测量(会话)
        计量节点=计量.节点
        所选节点=选择.截取节点(计量节点)
        被遮蔽=选择.被遮蔽序号
        if len(所选节点)!=len(被遮蔽) or any(#长度或逐位 seq 已经对不上
                所选节点[下标].序号!=被遮蔽[下标] for 下标 in range(len(所选节点))):
            raise 表面已变错误('compaction：选定表面在摘要开始前已变化')
        启发式合计=0
        路由合计=0
        for 节点 in 所选节点:
            启发式合计+=节点.启发式令牌
            路由合计+=节点.令牌
        return 类(
            选择.起点,选择.终点,选择.起点下标,选择.终点下标,被遮蔽,
            计量,所选节点,启发式合计,路由合计,摘要输入.从会话(会话,被遮蔽),
        )

@数据类(frozen=True)
class 摘要帧:
    '准备加上摘要产出和检查点消息'
    起点:int
    终点:int
    起点下标:int
    终点下标:int
    被遮蔽序号:tuple
    计量:object
    所选节点:tuple
    被遮蔽令牌:int
    路由令牌:int
    输入:摘要输入
    摘要:tuple
    原始输出:object
    语言模型流调用:bool
    提供方:str
    模型:str
    最大令牌:int|None
    用量:object
    检查点消息:object

    @classmethod
    def 构建(类,依赖:区间依赖,准备:压缩准备,智能体:object,压缩事务标识:str,来源命令标识:str|None,校验稳定:整表面稳定|所选跨度稳定,引用令牌:int=0)->摘要帧:
        '跑摘要钩子并装帧检查点，失败可恢复时按表面改写重试'
        while True:#失败还能恢复就按耐久改写重试
            try:
                摘要结果=依赖.摘要(准备.输入,智能体)
                break
            except Exception as 错误:
                校验稳定.校验(依赖,智能体.session,准备)
                if not 依赖.恢复(错误,智能体,准备.被遮蔽序号):
                    raise 错误
                准备=压缩准备.构建(依赖,智能体.session,表面选择.校验(智能体.session,准备.起点,准备.终点))
        #引用近期对话：预算用完或放不下就整条不要，绝不半截塞进去
        近期=近期对话引用.选取(准备.输入.消息,引用令牌,依赖.计量器)
        检查点消息=消息工具.创建用户消息({
            'content':摘要结果.成检查点内容(近期),
            'source':检查点来源工具.构造出处(压缩事务标识,来源命令标识),
        })
        检查点令牌=依赖.计量器.计价消息(检查点消息)
        路由合计=准备.路由令牌
        if 检查点令牌>=路由合计:#摘要没有变得更小
            raise 基础压缩错误(
                '摘要不小于被遮蔽的内容（'
                +str(检查点令牌)+' 估算装帧 token >= '+str(路由合计)+'）'
            )
        return 类(
            准备.起点,准备.终点,准备.起点下标,准备.终点下标,准备.被遮蔽序号,
            准备.计量,准备.所选节点,准备.被遮蔽令牌,准备.路由令牌,准备.输入,
            摘要结果.摘要,摘要结果.原始输出,摘要结果.语言模型流调用,
            摘要结果.提供方,摘要结果.模型,摘要结果.最大令牌,摘要结果.用量,
            检查点消息,
        )

@数据类(frozen=True)
class 压缩事务结果:
    '成功提交后的耐久结果。离开本包时再组回原键'
    压缩事务标识:str
    开始序号:int
    摘要序号:int
    摘要:tuple
    被遮蔽区间:闭区间
    被遮蔽序号:tuple
    被遮蔽令牌:int
    来源命令标识:str|None=None
    结束序号:int|None=None

    def 转字典(自身)->dict:
        '落盘或离开本包时的原键。缺席的命令和结束序号不写入'
        结果={
            'compactionId':自身.压缩事务标识,
            'startSeq':自身.开始序号,
            'summarySeq':自身.摘要序号,
            'summary':[dict(内容块) for 内容块 in 自身.摘要],
            'shadowedRange':自身.被遮蔽区间.转字典(),
            'shadowedSeqs':list(自身.被遮蔽序号),
            'shadowedTokenCount':自身.被遮蔽令牌,
        }
        if 自身.来源命令标识 is not None:
            结果['sourceCommandId']=自身.来源命令标识
        if 自身.结束序号 is not None:
            结果['endSeq']=自身.结束序号
        return 结果

    @classmethod
    def 提交正文(类,会话:会话,开始事件:会话事件,摘要帧:摘要帧)->压缩事务结果:
        '追加摘要与检查点消息，返回待补结束序号的耐久结果'
        #先拆帧；走过语言模型时 rawOutput 必须随标记一起落日志
        起点=摘要帧.起点
        终点=摘要帧.终点
        被遮蔽序号=摘要帧.被遮蔽序号
        被遮蔽令牌=摘要帧.被遮蔽令牌
        摘要=摘要帧.摘要
        提供方=摘要帧.提供方
        模型=摘要帧.模型
        最大令牌=摘要帧.最大令牌
        用量=摘要帧.用量
        检查点消息=摘要帧.检查点消息
        if 摘要帧.语言模型流调用 is True:
            调用记录={'rawOutput':None if 摘要帧.原始输出 is None else [dict(内容块) for 内容块 in 摘要帧.原始输出],'llmStreamCall':True}
        elif 摘要帧.原始输出 is None:
            调用记录={}
        else:
            调用记录={'rawOutput':[dict(内容块) for 内容块 in 摘要帧.原始输出]}
        #summary 与替换共用这一次命令判空，endSeq 留给完成压缩补
        开始数据=开始事件.数据
        摘要载荷={
            'compactionId':开始数据['compactionId'],
            'summary':[dict(内容块) for 内容块 in 摘要],
            'shadowedRange':闭区间(起点,终点).转字典(),
            'shadowedSeqs':list(被遮蔽序号),
            'shadowedTokenCount':被遮蔽令牌,
            'provider':提供方,
            'model':模型,
        }
        摘要载荷.update(调用记录)
        if 'sourceCommandId' in 开始数据 and 开始数据['sourceCommandId'] is not None:
            来源命令标识=开始数据['sourceCommandId']
        else:
            来源命令标识=None
        if 来源命令标识 is not None:
            摘要载荷['sourceCommandId']=来源命令标识
        if 最大令牌 is not None:
            摘要载荷['maxTokens']=最大令牌
        if 用量 is not None:
            摘要载荷['usage']=dict(用量)
        摘要事件=会话.追加('compaction/summary',摘要载荷)
        会话.追加('user/message',检查点消息,{
            'surfaceOp':{'op':'replace','startSeq':起点,'endSeq':终点},
            'sourceEventSeqs':[开始事件.序号,摘要事件.序号,*被遮蔽序号],
        })
        return 类(
            开始数据['compactionId'],
            开始事件.序号,
            摘要事件.序号,
            摘要,
            闭区间(起点,终点),
            tuple(被遮蔽序号),
            被遮蔽令牌,
            来源命令标识,
        )

    def 补结束序号(自身,结束事件:会话事件)->压缩事务结果:
        '补上结束事件的 seq'
        return 替换(自身,结束序号=结束事件.序号)

class 表面工具:
    '读取会话表面固定位置的只读工具'
    @staticmethod
    def 取系统头(会话:会话,头序号:int)->会话事件|None:
        '持有表面节点 0 的 system/message；否则 None'
        事件=会话.events[头序号]
        if 事件 is not None and 事件.类型=='system/message':
            return 事件
        return None

class 表面压缩事务:
    '一次已记入日志的表面压缩事务的生命周期'
    @staticmethod
    def 执行(依赖:区间依赖,会话:会话,起点:int,终点:int,智能体:object,选项:压缩选项)->压缩事务结果:
        '摘要所选区间、追加压缩事件，并按选项刷盘；返回成功的耐久压缩结果'
        #先确认区间合法且锁空闲，再区分回合之间的手动和回合内自动
        选择=表面选择.校验(会话,起点,终点)
        入口=压缩入口.扫描事件列表(会话.events)
        入口.校验未活动('compaction')
        if 选项.所有者 is None:
            if 入口.未结束回合 is not None:
                raise 压缩正忙('手动压缩：会话已有未结束的回合')
            所有者=None
        else:
            if 入口.未结束回合 is None:
                raise 基础压缩错误('compactRegion：没有打开的回合——自动压缩事件必须包在一个回合内')
            所有者=入口.未结束回合
        压缩事务标识=str(uuid.uuid4())
        生命周期=选项.生命周期字典(压缩事务标识,所有者)
        #start 落下后按稳定范围检查；摘要和提交无论成败都要写 end
        开始事件=会话.追加('compaction/start',生命周期)
        match 选项.稳定:
            case 整表面稳定() | 所选跨度稳定():
                校验稳定=选项.稳定
            case _:
                raise 基础压缩错误('压缩稳定规则无法识别：'+type(选项.稳定).__name__)
        失败=None
        刷盘失败=None
        结果=None
        try:
            准备=压缩准备.构建(依赖,会话,选择)
            摘要数据帧=摘要帧.构建(
                依赖,
                准备,
                智能体,
                压缩事务标识,
                选项.来源命令标识,
                校验稳定,
                选项.引用令牌,
            )
            校验稳定.校验(依赖,会话,摘要数据帧)
        except Exception as 错误:
            失败=压缩失败(错误,'summary')
        else:
            try:
                待完成=压缩事务结果.提交正文(会话,开始事件,摘要数据帧)
            except Exception as 错误:
                失败=压缩失败(错误,'commit')
            else:
                try:
                    结束事件=会话.追加('compaction/end',选项.生命周期字典(压缩事务标识,所有者))
                except Exception as 错误:
                    提交失败=压缩失败(错误,'commit')
                    if 选项.所有者 is None:
                        提交失败.抛手动错误()
                    raise
                结果=待完成.补结束序号(结束事件)
                if 选项.刷盘 is not None:
                    try:
                        选项.刷盘()
                    except Exception as 错误:
                        刷盘失败=错误
        if 失败 is not None:
            #摘要或提交正文失败：补写错误结束事件，关闭后才刷盘
            try:
                会话.追加('compaction/end',选项.生命周期字典(压缩事务标识,所有者,异常工具.错误链(失败.错误)))
            except Exception as 关闭错误:#关闭失败不得盖住原先的事务失败
                失败=压缩失败(关闭错误,'commit')
            else:
                if 选项.刷盘 is not None:
                    try:
                        选项.刷盘()
                    except Exception as 错误:
                        刷盘失败=错误
            if 选项.所有者 is None:
                失败.抛手动错误()
            raise 失败.错误
        if 刷盘失败 is not None:
            raise 压缩未能保存('手动压缩的耐久检查点失败',刷盘失败) from 刷盘失败
        return 结果

