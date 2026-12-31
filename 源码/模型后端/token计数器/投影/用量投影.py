'持久提供方报告 token 用量与上下文占用的纯折叠'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...llm import 助手流工具
lazy from ..异常 import 计量错误
lazy from .表面投影 import 表面投影工具
lazy from ....会话.会话投影 import 投影定义
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=['用量投影定义','压力投影定义']

用量桶键表=('uncachedInputTokens','outputTokens','cacheReadTokens','cacheWriteTokens')


class 用量桶工具:
    '提供方用量的四个互不相交累计桶。桶随投影检查点落盘，所以按原键保留 dict'
    @staticmethod
    def 空桶()->dict:
        '四个桶都从零开始'
        return {'uncachedInputTokens':0,'outputTokens':0,'cacheReadTokens':0,'cacheWriteTokens':0}

    @staticmethod
    def 拆桶(用量:dict)->dict:
        '从提供方用量拆成四个桶。缓存桶缺席按零计'
        缓存读=用量['cacheReadTokens'] if 'cacheReadTokens' in 用量 else None
        缓存写=用量['cacheWriteTokens'] if 'cacheWriteTokens' in 用量 else None
        return {
            'uncachedInputTokens':用量['inputTokens'],
            'outputTokens':用量['outputTokens'],#推理已含在输出里
            'cacheReadTokens':0 if 缓存读 is None else 缓存读,
            'cacheWriteTokens':0 if 缓存写 is None else 缓存写,
        }

    @staticmethod
    def 桶相等(左桶:dict,右桶:dict)->bool:
        '四个桶逐个相等'
        for 键名 in 用量桶键表:
            if 左桶[键名]!=右桶[键名]:
                return False
        return True

    @staticmethod
    def 替换累加(累计:dict,旧桶:dict|None,新桶:dict)->dict:
        '用新样本替换同一步旧样本后加进累计'
        if 旧桶 is None:
            return dict(新桶)
        结果={}
        for 键名 in 用量桶键表:
            结果[键名]=累计[键名]-旧桶[键名]+新桶[键名]
        return 结果

    @staticmethod
    def 提示词压力(用量:dict)->int:
        '一次请求的提示词侧压力：输入加缓存流量，不含输出'
        缓存读=用量['cacheReadTokens'] if 'cacheReadTokens' in 用量 else None
        缓存写=用量['cacheWriteTokens'] if 'cacheWriteTokens' in 用量 else None
        return 用量['inputTokens']+(0 if 缓存读 is None else 缓存读)+(0 if 缓存写 is None else 缓存写)

    @staticmethod
    def 合计令牌(用量:dict)->int:
        '合计互不相交的提供方用量桶，不把推理输出再计一次'
        return 用量桶工具.提示词压力(用量)+用量['outputTokens']

    @staticmethod
    def 事件用量(事件:会话事件)->dict|None:
        '一次耐久助手结算为其尝试报告的用量（若有）。用量是提供方线协议原样字典'
        种类=事件.类型
        数据=事件.数据
        if 种类=='assistant/message' and 'usage' in 数据:
            return 数据['usage']
        if 种类!='assistant/message' and 种类!='assistant/attempt':
            return None
        用量块=助手流工具.末条助手流块(数据['stream'] if 'stream' in 数据 else [],'usage')
        return None if 用量块 is None else 用量块.get('usage')


class 用量投影折叠:
    '按事件累计提供方报告的四桶用量，同一步用新样本替换旧样本'
    @staticmethod
    def 初态()->dict:
        'last 空着，下一步结算还没有可替换的样本'
        return {'totals':用量桶工具.空桶(),'last':None}

    @staticmethod
    def 转移(状态:dict,事件:会话事件)->dict:
        '折一条用量事件'
        种类=事件.类型
        数据=事件.数据
        #重试已经开始，同一步不能再拿旧样本来替换
        if 种类=='llm/retry-started':
            上一样本=状态['last']
            if 上一样本 is not None and 上一样本['turn']==数据['turn'] and 上一样本['step']==数据['step']:
                return {**状态,'last':None}
            return 状态
        if 种类!='assistant/message' and 种类!='assistant/attempt':
            return 状态
        用量=用量桶工具.事件用量(事件)
        if 用量 is None:
            return 状态
        回合=数据['turn']
        步=数据['step']
        桶=用量桶工具.拆桶(用量)
        上一样本=状态['last']
        旧桶=None
        if 上一样本 is not None and 上一样本['turn']==回合 and 上一样本['step']==步:
            旧桶=上一样本['buckets']
        if 旧桶 is not None and 用量桶工具.桶相等(旧桶,桶):
            return 状态
        return {
            'totals':用量桶工具.替换累加(状态['totals'],旧桶,桶),
            'last':{'turn':回合,'step':步,'buckets':桶},
        }

    @staticmethod
    def 视图(状态:dict)->dict:
        '对外只看累计'
        return 状态['totals']


class 压力投影折叠:
    '按事件折叠上下文占用：最近一次提供方压力加上此后的表面移动'
    @staticmethod
    def 初态()->dict:
        '窗口和压力要等事件才出现'
        return {'surfaceTokens':0}

    @staticmethod
    def 转移(状态:dict,事件:会话事件)->dict:
        '折一条压力事件。没有样本时不发布投影'
        折叠=表面投影工具.折叠(状态['claim'] if 'claim' in 状态 else None,事件)
        下一=状态
        if 事件.类型=='request/context':
            数据=事件.数据
            窗口=数据['contextWindow'] if 'contextWindow' in 数据 else None
            旧窗口=状态['contextWindow'] if 'contextWindow' in 状态 else None
            if 窗口!=旧窗口:
                if 窗口 is not None:
                    下一={**下一,'contextWindow':窗口}
                else:
                    下一={字段名:字段值 for 字段名,字段值 in 下一.items() if 字段名!='contextWindow'}
        用量=用量桶工具.事件用量(事件)
        if 用量 is not None:
            压力=用量桶工具.提示词压力(用量)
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

    @staticmethod
    def 视图(状态:dict)->dict:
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


用量投影定义=投影定义(
    'tokenUsage',2,None,用量投影折叠.初态,用量投影折叠.转移,
)

压力投影定义=投影定义(
    'contextPressure',4,None,压力投影折叠.初态,压力投影折叠.转移,
)
