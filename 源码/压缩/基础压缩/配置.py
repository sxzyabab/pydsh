'compaction-basic 的配置解析与路由模型政策合并'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 替换
lazy from ...工具.值 import 解析数据类,字段
lazy from ...基础设施.通用工具 import 是否整值数
lazy from .异常 import 基础压缩错误,目标压力配置错误

默认阈值比例=0.8#每个路由模型的默认请求压力比例
默认保留比例=0.16#每个路由模型的默认逐字尾部比例
默认引用比例=0.16#检查点引用近期对话的窗口比例
默认引用令牌=32768#检查点引用近期对话的绝对上限


@数据类(frozen=True)
class 路由目标:
    '一次摘要或压力决策用的提供方和模型。线上键只在收成它的那一处读取'
    提供方:str
    模型:str

    @classmethod
    def 从配置(类,配置值:dict|None)->路由目标|None:
        '从请求头或智能体选项的配置字典取出完整路由；缺一侧或为空时返回 None'
        if 配置值 is None:
            return None
        提供方=配置值['provider'] if 'provider' in 配置值 and 配置值['provider'] is not None else ''
        模型=配置值['model'] if 'model' in 配置值 and 配置值['model'] is not None else ''
        if len(提供方 or '')==0 or len(模型 or '')==0:
            return None
        return 类(提供方,模型)

    def 拼路由键(自身)->str:
        '提供方与模型拼成告警和诊断用的路由键'
        return 自身.提供方+'/'+自身.模型

@数据类(frozen=True)
class 比例保留:
    '按消息预算比例保留最近上下文'
    比例:float

@数据类(frozen=True)
class 令牌保留:
    '按绝对令牌数保留最近上下文'
    令牌:int

保留形态=比例保留 |令牌保留

@解析数据类(错误=基础压缩错误)
class 模型政策配置:
    '一条已校验的精确目标覆盖；未写的字段是 None，合并时继承服务级默认'
    提供方:str=字段(键名='provider',最小长度=1)
    模型:str=字段(键名='model',最小长度=1)
    阈值比例:float|None=字段(键名='thresholdRatio',正数=True,默认值=None)
    余量令牌:int|None=字段(键名='headroomTokens',最小值=0,默认值=None)
    保留尾部:bool|None=字段(键名='retainTail',默认值=None)
    保留比例:float|None=字段(键名='retainRatio',正数=True,默认值=None)
    保留令牌:int|None=字段(键名='retainTokens',最小值=0,默认值=None)
    引用比例:float|None=字段(键名='quoteRatio',正数=True,默认值=None)
    引用令牌:int|None=字段(键名='quoteTokens',最小值=0,默认值=None)
    摘要提供方:str|None=字段(键名='summarizationProvider',默认值=None)
    摘要模型:str|None=字段(键名='summarizationModel',默认值=None)
    最大令牌:int|None=字段(键名='maxTokens',最小值=1,默认值=None)
    溢出重试:int|None=字段(键名='maxOverflowRetries',最小值=0,默认值=None)

    def __post_init__(自身):
        '校验范围、互斥与摘要成对，与加载时的政策校验保持一致'
        if 自身.阈值比例 is not None and not (0<自身.阈值比例<=1):
            raise 基础压缩错误('thresholdRatio 必须在 (0, 1] 内')
        if 自身.保留比例 is not None and not (0<自身.保留比例<=1):
            raise 基础压缩错误('retainRatio 必须在 (0, 1] 内')
        if 自身.保留比例 is not None and 自身.保留令牌 is not None:
            raise 基础压缩错误('retainRatio 与 retainTokens 互斥')
        if 自身.摘要提供方 is None and 自身.摘要模型 is None:
            return
        if (自身.摘要提供方 is None or 自身.摘要模型 is None
                or (len(自身.摘要提供方)==0)!=(len(自身.摘要模型)==0)):
            raise 基础压缩错误(
                'summarizationProvider 与 summarizationModel 必须成对设置，同为空或同为非空')

    @classmethod
    def 从原始(类,原始条目:object,名称:str)->模型政策配置:
        '校验一条不受信任的精确目标覆盖并收成冻结值'
        try:
            return 类.解析(原始条目)
        except 基础压缩错误 as 错误:
            raise 基础压缩错误(名称+'：'+str(错误)) from None

    @classmethod
    def 解析表(类,已配置:object)->tuple:
        '校验精确目标表并拒绝重复路由'
        if 已配置 is None:
            return ()
        if not isinstance(已配置,list):
            raise 基础压缩错误('BasicCompactionConfig：modelPolicies 必须是数组')
        见过路由=set()
        结果=[]
        for 下标,原始条目 in enumerate(已配置):
            名称='BasicCompactionConfig: modelPolicies['+str(下标)+']'
            政策条目=类.从原始(原始条目,名称)
            路由键=政策条目.提供方+'\u0000'+政策条目.模型#用空字符拼路由，避免斜线撞键
            if 路由键 in 见过路由:
                raise 基础压缩错误(
                    'BasicCompactionConfig：模型政策重复，目标 '
                    +政策条目.提供方+'/'+政策条目.模型
                )
            见过路由.add(路由键)
            结果.append(政策条目)
        return tuple(结果)

@数据类(frozen=True)
class 压缩配置:
    '服务级已解析配置，保留形态和模型政策都是冻结值'
    阈值比例:float
    余量令牌:int
    保留尾部:bool
    保留:保留形态
    引用比例:float
    引用令牌:int
    摘要提供方:str
    摘要模型:str
    最大令牌:int
    溢出重试:int
    模型政策:tuple
    自动:bool

    @classmethod
    def 解析配置(类,配置:dict|None=None)->压缩配置:
        '解析服务级默认值与精确目标覆盖；单字段约束由加载时的 pydantic 声明负责'
        if 配置 is None:
            配置={}
        自动=配置['auto'] if 'auto' in 配置 else None
        余量令牌=65536 if ('headroomTokens' not in 配置 or 配置['headroomTokens'] is None) else 配置['headroomTokens']
        最大令牌=余量令牌 if ('maxTokens' not in 配置 or 配置['maxTokens'] is None) else 配置['maxTokens']
        阈值比例=默认阈值比例 if ('thresholdRatio' not in 配置 or 配置['thresholdRatio'] is None) else 配置['thresholdRatio']
        保留尾部=bool(配置['retainTail']) if ('retainTail' in 配置 and 配置['retainTail'] is not None) else False
        保留=配置解析工具.选择保留(
            配置['retainTokens'] if 'retainTokens' in 配置 else None,
            配置['retainRatio'] if 'retainRatio' in 配置 else None,
            比例保留(默认保留比例),
        )
        if 保留尾部:#只有保留尾部时比例才压阈值，引用形态下两个保留键不生效
            配置解析工具.校验比例保留(阈值比例,保留,'BasicCompactionConfig')
        引用比例=默认引用比例 if ('quoteRatio' not in 配置 or 配置['quoteRatio'] is None) else 配置['quoteRatio']
        引用令牌=默认引用令牌 if ('quoteTokens' not in 配置 or 配置['quoteTokens'] is None) else 配置['quoteTokens']
        #每条精确目标盖完生成上限和保留后，再核对比例没有压过阈值
        最大令牌显式=('maxTokens' in 配置 and 配置['maxTokens'] is not None)
        模型政策结果=[]
        for 下标,政策条目 in enumerate(模型政策配置.解析表(配置['modelPolicies'] if 'modelPolicies' in 配置 else None)):
            if 政策条目.最大令牌 is None and (not 最大令牌显式) and 政策条目.余量令牌 is not None:
                政策条目=替换(政策条目,最大令牌=政策条目.余量令牌)
            if 政策条目.保留尾部 if 政策条目.保留尾部 is not None else 保留尾部:
                覆盖阈值=阈值比例 if 政策条目.阈值比例 is None else 政策条目.阈值比例
                配置解析工具.校验比例保留(
                    覆盖阈值,
                    配置解析工具.选择保留(政策条目.保留令牌,政策条目.保留比例,保留),
                    'BasicCompactionConfig: modelPolicies['+str(下标)+']',
                )
            模型政策结果.append(政策条目)
        提供方=配置['summarizationProvider'] if 'summarizationProvider' in 配置 else None
        模型=配置['summarizationModel'] if 'summarizationModel' in 配置 else None
        溢出重试=1 if ('maxOverflowRetries' not in 配置 or 配置['maxOverflowRetries'] is None) else 配置['maxOverflowRetries']
        return 类(
            阈值比例,
            余量令牌,
            保留尾部,
            保留,
            引用比例,
            引用令牌,
            '' if 提供方 is None else 提供方,
            '' if 模型 is None else 模型,
            最大令牌,
            溢出重试,
            tuple(模型政策结果),
            True if 自动 is None else 自动,
        )

    def 解析目标政策(配置,目标:路由目标)->目标政策:
        '把精确目标覆盖合并到服务级默认上，返回容量缩放前的政策'
        #按提供方和模型找唯一一条精确覆盖
        覆盖=None
        for 政策条目 in 配置.模型政策:
            if 政策条目.提供方==目标.提供方 and 政策条目.模型==目标.模型:
                覆盖=政策条目
                break
        #保留只留一侧：覆盖优先，没写再继承服务级
        阈值比例=配置.阈值比例
        余量令牌=配置.余量令牌
        保留尾部=配置.保留尾部
        保留=配置.保留
        引用比例=配置.引用比例
        引用令牌=配置.引用令牌
        摘要提供方=配置.摘要提供方
        摘要模型=配置.摘要模型
        最大令牌=配置.最大令牌
        溢出重试=配置.溢出重试
        if 覆盖 is not None:
            if 覆盖.保留令牌 is not None:
                保留=令牌保留(覆盖.保留令牌)
            elif 覆盖.保留比例 is not None:
                保留=比例保留(覆盖.保留比例)
            if 覆盖.保留尾部 is not None:
                保留尾部=覆盖.保留尾部
            if 覆盖.阈值比例 is not None:
                阈值比例=覆盖.阈值比例
            if 覆盖.余量令牌 is not None:
                余量令牌=覆盖.余量令牌
            if 覆盖.引用比例 is not None:
                引用比例=覆盖.引用比例
            if 覆盖.引用令牌 is not None:
                引用令牌=覆盖.引用令牌
            if 覆盖.摘要提供方 is not None:
                摘要提供方=覆盖.摘要提供方
            if 覆盖.摘要模型 is not None:
                摘要模型=覆盖.摘要模型
            if 覆盖.最大令牌 is not None:
                最大令牌=覆盖.最大令牌
            if 覆盖.溢出重试 is not None:
                溢出重试=覆盖.溢出重试
        return 目标政策(
            目标.提供方,
            目标.模型,
            阈值比例,
            余量令牌,
            保留尾部,
            保留,
            引用比例,
            引用令牌,
            摘要提供方,
            摘要模型,
            最大令牌,
            溢出重试,
        )

@数据类(frozen=True)
class 目标政策:
    '一个路由目标合并后的政策'
    提供方:str
    模型:str
    阈值比例:float
    余量令牌:int
    保留尾部:bool
    保留:保留形态
    引用比例:float
    引用令牌:int
    摘要提供方:str
    摘要模型:str
    最大令牌:int
    溢出重试:int

    def 解析压缩规格(政策,上下文窗口:int,预留补全令牌:int)->压缩规格:
        '按窗口把政策收成压力和保留预算'
        #窗口或补全预留不合法时，按目标记下可抑制的配置错误
        目标键=政策.提供方+'/'+政策.模型
        if (not 是否整值数(上下文窗口)) or 上下文窗口<=0:
            raise 目标压力配置错误(
                目标键,
                'BasicCompactionConfig：contextWindow（'+str(上下文窗口)+'）必须是正整数',
            )
        if (not 是否整值数(预留补全令牌)) or 预留补全令牌<0:
            raise 目标压力配置错误(
                目标键,
                'BasicCompactionConfig：reservedCompletionTokens（'+str(预留补全令牌)+'）必须是非负整数',
            )
        #扣掉补全预留和余量后，还要剩下消息预算和压力预算
        消息预算=上下文窗口-预留补全令牌
        if 消息预算<=0:
            raise 目标压力配置错误(
                目标键,
                'compaction-basic：'+目标键+' 从其 '+str(上下文窗口)+' token 的上下文窗口中预留了 '
                +str(预留补全令牌)+' 个补全 token，没有剩下消息预算；请把适配器模型的 contextWindow 配得高于有效请求的 maxTokens',
            )
        压力预算=消息预算-政策.余量令牌
        if 压力预算<=0:
            raise 目标压力配置错误(
                目标键,
                'compaction-basic：'+目标键+' 从其 '+str(上下文窗口)+' token 的上下文窗口中预留了 '
                +str(预留补全令牌)+' 个补全 token 和 '+str(政策.余量令牌)+' 个余量 token，没有剩下压力预算；'
                +'请降低有效请求的 maxTokens 或压缩的 headroomTokens，或把适配器模型的 contextWindow 配得更大',
            )
        #阈值不超过压力预算；保留尾部时保留不小于阈值则这次压缩永远压不住
        阈值令牌=int(min(上下文窗口*政策.阈值比例,压力预算))
        if 政策.保留尾部:
            match 政策.保留:
                case 比例保留() as 保留项:
                    保留令牌=int(消息预算*保留项.比例)
                case 令牌保留() as 保留项:
                    保留令牌=保留项.令牌
                case _:
                    raise 基础压缩错误('保留形态无法识别：'+type(政策.保留).__name__)
            if 保留令牌>=阈值令牌:
                raise 目标压力配置错误(
                    目标键,
                    'BasicCompactionConfig: '+政策.提供方+'/'+政策.模型+' retainTokens '
                    +'（'+str(保留令牌)+'）必须小于阈值令牌 '+str(阈值令牌),
                )
        else:#引用形态下不保留原始尾部
            保留令牌=0
        #引用上限取窗口比例与绝对上限的较小者
        引用令牌=min(政策.引用令牌,int(上下文窗口*政策.引用比例))
        return 压缩规格(
            政策.提供方,
            政策.模型,
            上下文窗口,
            政策.阈值比例,
            阈值令牌,
            保留令牌,
            引用令牌,
            政策.保留尾部,
            政策.摘要提供方,
            政策.摘要模型,
            政策.最大令牌,
            政策.溢出重试,
        )

@数据类(frozen=True)
class 压缩规格:
    '按模型窗口缩放后的压力和保留'
    提供方:str
    模型:str
    上下文窗口:int
    阈值比例:float
    阈值令牌:int
    保留令牌:int
    引用令牌:int
    保留尾部:bool
    摘要提供方:str
    摘要模型:str
    最大令牌:int
    溢出重试:int

    def 是否达到阈值(自身,令牌总数:int)->bool:
        '估算令牌达到压力阈值时为真'
        return 令牌总数>=自身.阈值令牌

class 配置解析工具:
    '''跨字段关系的判定：保留形态选择与「比例保留不得压过阈值」。

    单字段的类型与范围由 基础压缩配置 的 pydantic 声明与 模型政策配置 的字段行给出，
    这里不重复。'''
    @staticmethod
    def 选择保留(保留令牌:object,保留比例:object,回退:比例保留|令牌保留)->比例保留|令牌保留:
        '显式保留形态优先于继承的回退形态'
        if 保留令牌 is not None:
            return 令牌保留(保留令牌)
        if 保留比例 is not None:
            return 比例保留(保留比例)
        return 回退

    @staticmethod
    def 校验比例保留(阈值比例:float,保留:比例保留|令牌保留,名称:str):
        '比例保留不得压过阈值'
        match 保留:
            case 比例保留() as 保留项:
                if 保留项.比例>=阈值比例:
                    raise 基础压缩错误(
                        名称+'：retainRatio（'+str(保留项.比例)+'）必须小于'
                        +'解析后的 thresholdRatio（'+str(阈值比例)+'）'
                    )
            case 令牌保留():
                return
            case _:
                raise 基础压缩错误('保留形态无法识别：'+type(保留).__name__)

