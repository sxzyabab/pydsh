'compaction-basic 的加载时校验与路由模型政策解析'
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 是否有限数,是否整值数

默认阈值比例=0.8#每个路由模型的默认请求压力比例
默认保留比例=0.16#每个路由模型的默认逐字尾部比例

政策配置键=(#顶层默认值与精确目标覆盖共用的字段
    'thresholdRatio',#压力阈值比例
    'headroomTokens',#压缩余量 token
    'retainRatio',#保留比例
    'retainTokens',#绝对保留 token
    'summarizationProvider',#摘要提供方
    'summarizationModel',#摘要模型
    'maxTokens',#生成上限
    'compactionRetries',#压缩重试
    'maxOverflowRetries',#溢出重试
)

基础压缩配置键集合=frozenset(政策配置键+('modelPolicies','auto'))
模型政策键集合=frozenset(('provider','model')+政策配置键)

@数据类(frozen=True)
class 路由目标:
    '一次摘要或压力决策用的提供方和模型。线上键只在收成它的那一处读取'
    提供方:object
    模型:object

@数据类(frozen=True)
class 保留形态:
    '恰好一种保留。没选的那一侧是 None'
    比例:object=None
    令牌:object=None

@数据类(frozen=True)
class 压缩配置:
    '服务级已解析配置。模型政策仍是配置里抄下来的覆盖条目'
    阈值比例:object
    余量令牌:int
    保留比例:object
    保留令牌:object
    摘要提供方:str
    摘要模型:str
    最大令牌:int
    压缩重试:int
    溢出重试:int
    模型政策:tuple
    自动:bool

@数据类(frozen=True)
class 目标政策:
    '一个路由目标合并后的政策'
    提供方:str
    模型:str
    阈值比例:object
    余量令牌:int
    保留比例:object
    保留令牌:object
    摘要提供方:str
    摘要模型:str
    最大令牌:int
    压缩重试:int
    溢出重试:int

@数据类(frozen=True)
class 压缩规格:
    '按模型窗口缩放后的压力和保留'
    提供方:str
    模型:str
    上下文窗口:int
    阈值比例:object
    阈值令牌:int
    保留令牌:int
    摘要提供方:str
    摘要模型:str
    最大令牌:int
    压缩重试:int
    溢出重试:int

from .异常 import 基础压缩错误,目标压力配置错误

def 校验非空字符串(名称,值):
    '字段须为非空字符串'
    if (not isinstance(值,str)) or len(值)==0:
        raise 基础压缩错误(名称+' 必须是非空字符串')

def 校验正整数(名称,值):
    '字段须为正整数'
    if (not 是否整值数(值)) or 值<=0:
        raise 基础压缩错误(名称+'（'+str(值)+'）必须是正整数')

def 校验非负整数(名称,值):
    '字段须为非负整数'
    if (not 是否整值数(值)) or 值<0:
        raise 基础压缩错误(名称+'（'+str(值)+'）必须是非负整数')

def 校验比例(名称,值):
    '字段须为 (0, 1] 内的有限数'
    if (not 是否有限数(值)) or 值<=0 or 值>1:
        raise 基础压缩错误(名称+'（'+str(值)+'）必须是 (0, 1] 内的数')

def 校验键集(配置,键集合,名称):
    '拒绝未知键'
    for 键 in 配置:
        if 键 not in 键集合:
            raise 基础压缩错误(名称+': unknown key "'+str(键)+'"')

def 校验摘要成对(配置,名称):
    '摘要提供方与模型须同为空或同为非空'
    提供方=配置['summarizationProvider'] if 'summarizationProvider' in 配置 else None
    模型=配置['summarizationModel'] if 'summarizationModel' in 配置 else None
    if 提供方 is not None and (not isinstance(提供方,str)):
        raise 基础压缩错误(名称+'.summarizationProvider 必须是字符串')
    if 模型 is not None and (not isinstance(模型,str)):
        raise 基础压缩错误(名称+'.summarizationModel 必须是字符串')
    if 提供方 is None and 模型 is None:#两边都没写，留给上层继承
        return
    if 提供方 is None or 模型 is None or ((len(提供方)==0)!=(len(模型)==0)):
        raise 基础压缩错误(
            名称+'：summarizationProvider 与 summarizationModel 必须成对设置，'
            +'同为空或同为非空'
        )

def 校验政策(配置,名称):
    '校验政策字段类型与互斥保留'
    阈值比例=配置['thresholdRatio'] if 'thresholdRatio' in 配置 else None
    余量令牌=配置['headroomTokens'] if 'headroomTokens' in 配置 else None
    保留比例=配置['retainRatio'] if 'retainRatio' in 配置 else None
    保留令牌=配置['retainTokens'] if 'retainTokens' in 配置 else None
    最大令牌=配置['maxTokens'] if 'maxTokens' in 配置 else None
    压缩重试=配置['compactionRetries'] if 'compactionRetries' in 配置 else None
    溢出重试=配置['maxOverflowRetries'] if 'maxOverflowRetries' in 配置 else None
    if 阈值比例 is not None:
        校验比例(名称+'.thresholdRatio',阈值比例)
    if 余量令牌 is not None:
        校验非负整数(名称+'.headroomTokens',余量令牌)
    if 保留比例 is not None:
        校验比例(名称+'.retainRatio',保留比例)
    if 保留令牌 is not None:
        校验非负整数(名称+'.retainTokens',保留令牌)
    if 保留比例 is not None and 保留令牌 is not None:
        raise 基础压缩错误(名称+'：retainRatio 与 retainTokens 互斥')
    if 最大令牌 is not None:
        校验正整数(名称+'.maxTokens',最大令牌)
    if 压缩重试 is not None:
        校验非负整数(名称+'.compactionRetries',压缩重试)
    if 溢出重试 is not None:
        校验非负整数(名称+'.maxOverflowRetries',溢出重试)
    校验摘要成对(配置,名称)

def 校验模型政策(源,名称):
    '校验一条不受信任的精确目标覆盖'
    if not isinstance(源,dict):
        raise 基础压缩错误(名称+' 必须是对象')
    校验键集(源,模型政策键集合,名称)
    校验非空字符串(名称+'.provider',源['provider'] if 'provider' in 源 else None)
    校验非空字符串(名称+'.model',源['model'] if 'model' in 源 else None)
    校验政策(源,名称)

def 解析模型政策表(已配置):
    '校验精确目标表'
    if 已配置 is None:
        return []
    if not isinstance(已配置,list):
        raise 基础压缩错误('BasicCompactionConfig：modelPolicies 必须是数组')
    见过的路由=set()
    结果=[]
    for 下标,源 in enumerate(已配置):
        名称='BasicCompactionConfig: modelPolicies['+str(下标)+']'
        校验模型政策(源,名称)
        键=str(源['provider'])+'\u0000'+str(源['model'])#\\0 拼路由，避免斜线撞键
        if 键 in 见过的路由:
            raise 基础压缩错误(
                'BasicCompactionConfig：模型政策重复，目标 '
                +str(源['provider'])+'/'+str(源['model'])
            )
        见过的路由.add(键)
        结果.append(dict(源))#浅拷贝，后面改生成上限不能写回调用方
    return 结果

def 解析保留(配置,回退):
    '恰好一种保留形态'
    if 'retainTokens' in 配置 and 配置['retainTokens'] is not None:#绝对 token 优先于比例
        return 保留形态(令牌=配置['retainTokens'])
    if 'retainRatio' in 配置 and 配置['retainRatio'] is not None:
        return 保留形态(比例=配置['retainRatio'])
    return 回退

def 校验比例保留(阈值比例,保留,名称):
    '比例保留不得压过阈值'
    if 保留.比例 is not None and 保留.比例>=阈值比例:
        raise 基础压缩错误(
            名称+'：retainRatio（'+str(保留.比例)+'）必须小于'
            +'解析后的 thresholdRatio（'+str(阈值比例)+'）'
        )

def 解析配置(配置=None):
    '返回分离的不可变默认值与已校验精确目标覆盖'
    #缺省先收成服务级预算，未知键和非法字段在这里拒绝
    if 配置 is None:
        配置={}
    校验键集(配置,基础压缩配置键集合,'BasicCompactionConfig')
    校验政策(配置,'BasicCompactionConfig')
    自动=配置['auto'] if 'auto' in 配置 else None
    if 自动 is not None and (not isinstance(自动,bool)):
        raise 基础压缩错误('BasicCompactionConfig：auto 必须是布尔')
    余量令牌=65536 if ('headroomTokens' not in 配置 or 配置['headroomTokens'] is None) else 配置['headroomTokens']
    最大令牌=余量令牌 if ('maxTokens' not in 配置 or 配置['maxTokens'] is None) else 配置['maxTokens']
    校验正整数('BasicCompactionConfig.maxTokens（显式给出，或来自 headroomTokens）',最大令牌)
    阈值比例=默认阈值比例 if ('thresholdRatio' not in 配置 or 配置['thresholdRatio'] is None) else 配置['thresholdRatio']
    保留=解析保留(配置,保留形态(比例=默认保留比例))
    校验比例保留(阈值比例,保留,'BasicCompactionConfig')

    #每条精确目标盖完生成上限和保留后，再核对比例没有压过阈值
    模型政策列表=解析模型政策表(配置['modelPolicies'] if 'modelPolicies' in 配置 else None)
    for 下标,政策 in enumerate(模型政策列表):
        if ('maxTokens' not in 政策 or 政策['maxTokens'] is None) and ('maxTokens' not in 配置 or 配置['maxTokens'] is None) and ('headroomTokens' in 政策 and 政策['headroomTokens'] is not None):
            政策['maxTokens']=政策['headroomTokens']
        覆盖上限=政策['maxTokens'] if 'maxTokens' in 政策 and 政策['maxTokens'] is not None else 最大令牌
        校验正整数('BasicCompactionConfig：modelPolicies['+str(下标)+'].maxTokens（显式给出，或来自 headroomTokens）',覆盖上限)
        覆盖阈值=阈值比例 if ('thresholdRatio' not in 政策 or 政策['thresholdRatio'] is None) else 政策['thresholdRatio']
        校验比例保留(
            覆盖阈值,
            解析保留(政策,保留),
            'BasicCompactionConfig: modelPolicies['+str(下标)+']',
        )
    提供方=配置['summarizationProvider'] if 'summarizationProvider' in 配置 else None
    模型=配置['summarizationModel'] if 'summarizationModel' in 配置 else None
    if 'compactionRetries' not in 配置 or 配置['compactionRetries'] is None:
        压缩重试=1
    else:
        压缩重试=配置['compactionRetries']
    if 'maxOverflowRetries' not in 配置 or 配置['maxOverflowRetries'] is None:
        溢出重试=1
    else:
        溢出重试=配置['maxOverflowRetries']
    return 压缩配置(
        阈值比例,
        余量令牌,
        保留.比例,
        保留.令牌,
        '' if 提供方 is None else 提供方,
        '' if 模型 is None else 模型,
        最大令牌,
        压缩重试,
        溢出重试,
        tuple(模型政策列表),
        True if 自动 is None else 自动,
    )

def 取覆盖(源,键,默认):
    '覆盖条目没写这个字段时用服务级默认'
    if 键 not in 源 or 源[键] is None:
        return 默认
    return 源[键]

def 解析目标政策(配置,目标):
    '返回模型容量缩放之前的政策。目标已是路由目标'
    #按提供方和模型找唯一一条精确覆盖
    覆盖=None
    for 政策 in 配置.模型政策:
        if 政策['provider']==目标.提供方 and 政策['model']==目标.模型:
            覆盖=政策
            break
    #保留只留一侧：覆盖优先，没写再继承服务级
    继承比例=配置.保留比例
    继承令牌=配置.保留令牌
    源=覆盖 if 覆盖 is not None else {}
    保留比例,保留令牌=None,None
    if 'retainTokens' in 源 and 源['retainTokens'] is not None:
        保留令牌=源['retainTokens']
    elif 'retainRatio' in 源 and 源['retainRatio'] is not None:
        保留比例=源['retainRatio']
    elif 继承令牌 is not None:
        保留令牌=继承令牌
    else:
        保留比例=继承比例
    #其余字段没写就用服务级默认
    return 目标政策(
        目标.提供方,
        目标.模型,
        取覆盖(源,'thresholdRatio',配置.阈值比例),
        取覆盖(源,'headroomTokens',配置.余量令牌),
        保留比例,
        保留令牌,
        取覆盖(源,'summarizationProvider',配置.摘要提供方),
        取覆盖(源,'summarizationModel',配置.摘要模型),
        取覆盖(源,'maxTokens',配置.最大令牌),
        取覆盖(源,'compactionRetries',配置.压缩重试),
        取覆盖(源,'maxOverflowRetries',配置.溢出重试),
    )

def 解析压缩规格(政策,上下文窗口,预留补全令牌):
    '按窗口把政策收成压力和保留预算'
    #窗口或补全预留不合法时，按目标记下可抑制的配置错误
    目标键=str(政策.提供方)+'/'+str(政策.模型)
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
            'compaction-basic：'+目标键+' 从其 '+str(上下文窗口)+' token 的上下文窗口中预留了 '+str(预留补全令牌)+' 个补全 token，没有剩下消息预算；请把适配器模型的 contextWindow 配得高于有效请求的 maxTokens',
        )
    压力预算=消息预算-政策.余量令牌
    if 压力预算<=0:
        raise 目标压力配置错误(
            目标键,
            'compaction-basic：'+目标键+' 从其 '+str(上下文窗口)+' token 的上下文窗口中预留了 '+str(预留补全令牌)+' 个补全 token 和 '+str(政策.余量令牌)+' 个余量 token，没有剩下压力预算；请降低有效请求的 maxTokens 或压缩的 headroomTokens，或把适配器模型的 contextWindow 配得更大',
        )
    #阈值不超过压力预算；保留不小于阈值则这次压缩永远压不住
    阈值令牌=int(min(上下文窗口*政策.阈值比例,压力预算))
    if 政策.保留令牌 is None:
        保留令牌=int(消息预算*政策.保留比例)
    else:
        保留令牌=政策.保留令牌
    if 保留令牌>=阈值令牌:
        raise 目标压力配置错误(
            目标键,
            'BasicCompactionConfig: '+str(政策.提供方)+'/'
            +str(政策.模型)+' retainTokens '
            +'（'+str(保留令牌)+'）必须小于阈值令牌 '+str(阈值令牌),
        )
    return 压缩规格(
        政策.提供方,
        政策.模型,
        上下文窗口,
        政策.阈值比例,
        阈值令牌,
        保留令牌,
        政策.摘要提供方,
        政策.摘要模型,
        政策.最大令牌,
        政策.压缩重试,
        政策.溢出重试,
    )
