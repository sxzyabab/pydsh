'持久提供方报告 token 用量与上下文占用的纯折叠'
from ...llm import 末次助手流块
from ..异常 import 计量错误
from .表面投影 import 折叠表面投影

__all__=['用量投影定义','压力投影定义']#仅中文公开名

def 空用量桶():
    return {'uncachedInputTokens':0,'outputTokens':0,'cacheReadTokens':0,'cacheWriteTokens':0}

def 拆用量桶(用量):
    '从提供方用量拆成四个桶'
    缓存读=用量['cacheReadTokens'] if 'cacheReadTokens' in 用量 else None
    缓存写=用量['cacheWriteTokens'] if 'cacheWriteTokens' in 用量 else None
    return {
        'uncachedInputTokens':用量['inputTokens'],
        'outputTokens':用量['outputTokens'],#推理已含在输出里
        'cacheReadTokens':0 if 缓存读 is None else 缓存读,
        'cacheWriteTokens':0 if 缓存写 is None else 缓存写,
    }

def 桶相等(左桶,右桶):
    return (
        左桶['uncachedInputTokens']==右桶['uncachedInputTokens']
        and 左桶['outputTokens']==右桶['outputTokens']
        and 左桶['cacheReadTokens']==右桶['cacheReadTokens']
        and 左桶['cacheWriteTokens']==右桶['cacheWriteTokens']
    )

def 替换累加(累计,旧桶,新桶):
    '用新样本替换同一步旧样本后加进累计'
    旧未缓存=0 if 旧桶 is None else 旧桶['uncachedInputTokens']
    旧输出=0 if 旧桶 is None else 旧桶['outputTokens']
    旧读=0 if 旧桶 is None else 旧桶['cacheReadTokens']
    旧写=0 if 旧桶 is None else 旧桶['cacheWriteTokens']
    return {
        'uncachedInputTokens':累计['uncachedInputTokens']-旧未缓存+新桶['uncachedInputTokens'],
        'outputTokens':累计['outputTokens']-旧输出+新桶['outputTokens'],
        'cacheReadTokens':累计['cacheReadTokens']-旧读+新桶['cacheReadTokens'],
        'cacheWriteTokens':累计['cacheWriteTokens']-旧写+新桶['cacheWriteTokens'],
    }

def 提示词压力(用量):
    '一次请求的提示词侧压力：输入加缓存流量，不含输出'
    缓存读=用量['cacheReadTokens'] if 'cacheReadTokens' in 用量 else None
    缓存写=用量['cacheWriteTokens'] if 'cacheWriteTokens' in 用量 else None
    return 用量['inputTokens']+(0 if 缓存读 is None else 缓存读)+(0 if 缓存写 is None else 缓存写)

def 事件用量(事件):
    '一次耐久助手结算为其尝试报告的用量（若有）'
    种类=事件['type']
    数据=事件['data']
    if 种类=='assistant/message' and 'usage' in 数据:
        return 数据['usage']
    if 种类!='assistant/message' and 种类!='assistant/attempt':
        return None
    用量块=末次助手流块(数据['stream'] if 'stream' in 数据 else [],'usage')
    return None if 用量块 is None else 用量块.get('usage')

def 用量初态():
    'last 空着，下一步结算还没有可替换的样本'
    return {'totals':空用量桶(),'last':None}

def 用量转移(状态,事件):
    '同一步用新样本换旧样本'
    种类=事件['type']
    数据=事件['data']
    #重试已经开始，同一步不能再拿旧样本来替换
    if 种类=='llm/retry-started':
        上一样本=状态['last']
        if 上一样本 is not None and 上一样本['turn']==数据['turn'] and 上一样本['step']==数据['step']:
            return {**状态,'last':None}
        return 状态
    if 种类!='assistant/message' and 种类!='assistant/attempt':
        return 状态
    用量=事件用量(事件)
    if 用量 is None:
        return 状态
    回合=数据['turn']
    步=数据['step']
    桶=拆用量桶(用量)
    上一样本=状态['last']
    旧桶=None
    if 上一样本 is not None and 上一样本['turn']==回合 and 上一样本['step']==步:
        旧桶=上一样本['buckets']
    if 旧桶 is not None and 桶相等(旧桶,桶):
        return 状态
    return {'totals':替换累加(状态['totals'],旧桶,桶),'last':{'turn':回合,'step':步,'buckets':桶}}

def 用量视图(状态):
    '对外只看累计'
    return 状态['totals']

def 压力初态():
    '窗口和压力要等事件才出现'
    return {'surfaceTokens':0}

def 压力转移(状态,事件):
    '折一条压力事件'
    折叠=折叠表面投影(状态['claim'] if 'claim' in 状态 else None,事件)
    下一=状态
    if 事件['type']=='request/context':
        数据=事件['data']
        窗口=数据['contextWindow'] if 'contextWindow' in 数据 else None
        旧窗口=状态['contextWindow'] if 'contextWindow' in 状态 else None
        if 窗口!=旧窗口:
            if 窗口 is not None:
                下一={**下一,'contextWindow':窗口}
            else:
                下一={字段名:字段值 for 字段名,字段值 in 下一.items() if 字段名!='contextWindow'}
    用量=事件用量(事件)
    if 用量 is not None:
        压力=提示词压力(用量)
        旧压力=下一['pressureTokens'] if 'pressureTokens' in 下一 else None
        采样表面=下一['sampledSurfaceTokens'] if 'sampledSurfaceTokens' in 下一 else None
        if 压力!=旧压力 or 采样表面!=下一['surfaceTokens']:
            下一={**下一,'pressureTokens':压力,'sampledSurfaceTokens':下一['surfaceTokens']}#在加入表面之前盖戳
    if 折叠.增量!=0:
        下一={**下一,'surfaceTokens':下一['surfaceTokens']+折叠.增量}
    if ('claim' not in 状态 or 状态['claim'] is None) and 折叠.声明 is None:
        return 下一
    无声明={字段名:字段值 for 字段名,字段值 in 下一.items() if 字段名!='claim'}
    if 折叠.声明 is None:
        return 无声明
    return {**无声明,'claim':折叠.声明}

def 压力视图(状态):
    '有样本后才给出投影令牌'
    结果={}
    if 'contextWindow' in 状态:
        结果['contextWindow']=状态['contextWindow']
    if 'pressureTokens' in 状态:
        结果['pressureTokens']=状态['pressureTokens']
    if 'pressureTokens' not in 状态 or 'sampledSurfaceTokens' not in 状态:
        return 结果
    #投影是采样压力加上此后的表面移动，不小于零
    结果['projectedTokens']=max(0,状态['pressureTokens']+状态['surfaceTokens']-状态['sampledSurfaceTokens'])
    return 结果

class 用量视图模式:
    '用量投影线路载荷模式'
    @staticmethod
    def parse(待测值):
        '四个桶都必须是非负整数'
        if not isinstance(待测值,dict):
            raise 计量错误('tokenUsage 视图必须是对象')
        需要=('uncachedInputTokens','outputTokens','cacheReadTokens','cacheWriteTokens')
        for 字段名 in 待测值:
            if 字段名 not in 需要:
                raise 计量错误(f'tokenUsage 视图有未知键 {字段名!r}')
        结果={}
        for 字段名 in 需要:
            if 字段名 not in 待测值:
                raise 计量错误(f'tokenUsage 视图缺少键 {字段名!r}')
            数字=待测值[字段名]
            #bool 也是 int，先排除再判断非负
            if isinstance(数字,bool) or not isinstance(数字,(int,float)) or 数字!=int(数字) or 数字<0:
                raise 计量错误(f'tokenUsage 视图的 {字段名} 必须是非负整数')
            结果[字段名]=int(数字)
        return 结果

class 压力视图模式:
    '压力投影线路载荷模式'
    @staticmethod
    def parse(待测值):
        '窗口要正整数，压力和投影要非负整数'
        if not isinstance(待测值,dict):
            raise 计量错误('contextPressure 视图必须是对象')
        结果={}
        for 字段名 in 待测值:
            if 字段名 not in ('pressureTokens','projectedTokens','contextWindow'):
                raise 计量错误(f'contextPressure 视图有未知键 {字段名!r}')
            数字=待测值[字段名]
            #bool 也是 int，窗口要正数、其余要非负，都得先排除它
            if 字段名=='contextWindow':
                if isinstance(数字,bool) or not isinstance(数字,(int,float)) or 数字!=int(数字) or 数字<=0:
                    raise 计量错误(f'contextPressure 视图的 {字段名} 非法')
            else:
                if isinstance(数字,bool) or not isinstance(数字,(int,float)) or 数字!=int(数字) or 数字<0:
                    raise 计量错误(f'contextPressure 视图的 {字段名} 非法')
            结果[字段名]=int(数字)
        return 结果

用量投影定义={
    'key':'tokenUsage',
    'schema':用量视图模式,
    'init':用量初态,
    'apply':用量转移,
    'view':用量视图,
    'stateVersion':2,#状态版本（嵌入流结算）
}

压力投影定义={
    'key':'contextPressure',
    'schema':压力视图模式,
    'init':压力初态,
    'apply':压力转移,
    'view':压力视图,
    'stateVersion':4,
}
