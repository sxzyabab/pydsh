'pi-ai 适配器的配置模式与提供方配置校验'
import math
from .. import llm
from ...依赖.schemastery import 字符串字段,整数字段,列表字段,复合类型字段,常量字段,字典字段,布尔字段,枚举字段,自然数字段,数字字段
from ...凭据.凭据 import 凭证引用
from ...工具.超时 import 定时器延迟上限毫秒
from .异常 import 配置错误,目录错误
from .目录 import (
    模态列表,
    解析路由模型,
    受支持思考格式,
    思考档位列表,
    目录路由请求,
)
from .提供方 import 构建提供方,受支持协议,路由规格
from ...配置.配置 import json深度相等

__all__=(#仅中文公开名
    '默认流空闲超时毫秒','默认上下文窗口','默认最大输出','默认输入',
    '默认最大请求图字节','默认请求图像素预算','默认请求图最大字节',
    '思考预算模式','兼容配置模式','推理力度模式','模型字段','模型配置模式','模型覆盖模式',
    '路由配置模式','配置模式','断言可服务','拒绝已删字段','解析配置表',
)

默认流空闲超时毫秒=300000
默认上下文窗口=262144
默认最大输出=32768
默认输入=('text',)
默认最大请求图字节=20*1024*1024#按 base64 载荷计
默认请求图像素预算=2048*2048
默认请求图最大字节=1024*1024

思考预算模式={
    'minimal':数字字段(),
    'low':数字字段(),
    'medium':数字字段(),
    'high':数字字段(),
}

兼容配置模式={
    'thinkingFormat':枚举字段(*list(受支持思考格式)),
    'supportsReasoningEffort':布尔字段(),
}

推理力度模式=枚举字段(*list(思考档位列表))#档位到线路拼写

模型字段={
    'name':字符串字段(),
    'contextWindow':整数字段(最小=1),
    'maxTokens':整数字段(最小=1),
    'input':列表字段(枚举字段(*list(模态列表))),
    'reasoningEfforts':复合类型字段(常量字段(False),推理力度模式),#false 关掉，否则是档位表
    'compat':兼容配置模式,
}

模型配置模式={
    'id':字符串字段(可空=False),
    **模型字段,
}

模型覆盖模式=模型字段#覆盖不带 id，标识就是字典键

路由配置模式={
    'apiKeyEnv':字符串字段(),
    'displayName':字符串字段(),
    #'api':枚举字段(*list(受支持协议())),#协议
    'baseURL':字符串字段(),
    #'models':字典字段(模型配置模式),#模型列表
    #'modelOverrides':字典字段(模型覆盖模式),#按id覆盖
    'compat':兼容配置模式,
    'defaultContextWindow':整数字段(最小=1,默认值=默认上下文窗口),
    'defaultMaxTokens':整数字段(最小=1,默认值=默认最大输出),
    'defaultInput':列表字段(枚举字段(*list(模态列表)),默认值=list(默认输入)),
    #'headers':字典字段(字符串字段()),#头
    'reasoning':枚举字段(*list(思考档位列表)),
    'thinkingBudgets':思考预算模式,
    'cacheRetention':枚举字段('none','short','long'),
    'transport':枚举字段('sse','websocket','websocket-cached','auto'),
    'timeoutMs':自然数字段(),
    'websocketConnectTimeoutMs':自然数字段(),
    'streamIdleTimeoutMs':数字字段(最小=5e-324,最大=定时器延迟上限毫秒,默认值=默认流空闲超时毫秒),
    'maxRequestImageBytes':整数字段(最小=1,默认值=默认最大请求图字节),
    'requestImagePixelBudget':整数字段(最小=1,默认值=默认请求图像素预算),
    'requestImageMaxBytes':整数字段(最小=1,默认值=默认请求图最大字节),
    #'retryPolicy':llm.重试政策模式,#重试政策
}

配置模式={
    #'providers':字典字段(路由配置模式,默认值={}),#路由字典，默认空
}#插件配置模式；中文名，无英文 Config 别名

def 断言可服务(配置,先前=None):
    '拒绝新增或变更且无法服务的提供方配置。未变的已存配置不阻塞编辑另一提供方'
    提供方表=配置['providers'] if 'providers' in 配置 else {}
    先前表=(先前['providers'] if 先前 is not None and 'providers' in 先前 else {}) if 先前 is not None else {}
    变更={}
    for 提供方,配置项 in 提供方表.items():
        旧配置=先前表[提供方] if 提供方 in 先前表 else None
        if not json深度相等(配置项,旧配置):
            变更[提供方]=配置项
    解析配置表(变更)

def 拒绝已删字段(提供方,来源):
    '拒绝已删除的预发布配置字段并点名其替换。来源为单条路由 dict'
    if 'provider' in 来源:
        raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 写了 provider，这个字段已经改到 providers 字典的键上')
    if 'maxRetries' in 来源 or 'maxRetryDelayMs' in 来源:
        raise 配置错误(
            f'llm-pi-ai: 提供方 "{提供方}" 写了 maxRetries 或 maxRetryDelayMs，这些字段已删除；恢复请交给 llm-retry',
        )

def 解析配置表(提供方表,校验='strict'):
    '解析标量默认并物化每路由可服务模型。校验为 strict 或 deferred'
    if isinstance(提供方表,list):
        raise 配置错误('llm-pi-ai: providers 现在是按提供方路由键控的字典，不是配置数组')
    #缺席当空表。空 dict 仍要迭代，不能用 or，否则和 JS 真值分叉
    if 提供方表 is None:
        条目列表=[]
    else:
        条目列表=list(提供方表.items())
    已校验={}
    for 提供方,来源 in 条目列表:
        拒绝已删字段(提供方,来源)
        if len(提供方)==0:
            raise 配置错误('llm-pi-ai: 提供方名字不能为空')
        if 'baseURL' in 来源 and 来源['baseURL'] is not None and len(来源['baseURL'])==0:
            raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 baseURL 是空的')
        if 'displayName' in 来源 and 来源['displayName'] is not None and len(来源['displayName'])==0:
            raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的展示名是空的')
        #显式写出的 0、空串或空列表不能被默认值吞掉，缺席才用默认
        if 'streamIdleTimeoutMs' in 来源 and 来源['streamIdleTimeoutMs'] is not None:
            空闲超时=来源['streamIdleTimeoutMs']
        else:
            空闲超时=默认流空闲超时毫秒
        if (not math.isfinite(空闲超时)) or 空闲超时<=0 or 空闲超时>定时器延迟上限毫秒:
            raise 配置错误(
                f'llm-pi-ai: 提供方 "{提供方}" 的 streamIdleTimeoutMs 必须是不超过 {定时器延迟上限毫秒} 的正有限数',
            )
        if 'maxRequestImageBytes' in 来源 and 来源['maxRequestImageBytes'] is not None:
            最大请求图字节=来源['maxRequestImageBytes']
        else:
            最大请求图字节=默认最大请求图字节
        if (not isinstance(最大请求图字节,int) or isinstance(最大请求图字节,bool) or 最大请求图字节<=0):
            raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 maxRequestImageBytes 必须是正整数')
        if 'requestImagePixelBudget' in 来源 and 来源['requestImagePixelBudget'] is not None:
            请求图像素预算=来源['requestImagePixelBudget']
        else:
            请求图像素预算=默认请求图像素预算
        if (not isinstance(请求图像素预算,int) or isinstance(请求图像素预算,bool) or 请求图像素预算<=0):
            raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 requestImagePixelBudget 必须是正整数')
        if 'requestImageMaxBytes' in 来源 and 来源['requestImageMaxBytes'] is not None:
            请求图最大字节=来源['requestImageMaxBytes']
        else:
            请求图最大字节=默认请求图最大字节
        if (not isinstance(请求图最大字节,int) or isinstance(请求图最大字节,bool) or 请求图最大字节<=0):
            raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 requestImageMaxBytes 必须是正整数')
        if 'defaultInput' in 来源 and 来源['defaultInput'] is not None:
            默认模态=list(来源['defaultInput'])
        else:
            默认模态=list(默认输入)
        if len(默认模态)==0:
            raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 defaultInput 至少要有一种模态')
        if 'displayName' in 来源 and 来源['displayName'] is not None:
            展示名=来源['displayName']
        else:
            展示名=提供方
        if 'defaultContextWindow' in 来源 and 来源['defaultContextWindow'] is not None:
            默认窗口=来源['defaultContextWindow']
        else:
            默认窗口=默认上下文窗口
        if 'defaultMaxTokens' in 来源 and 来源['defaultMaxTokens'] is not None:
            默认上限=来源['defaultMaxTokens']
        else:
            默认上限=默认最大输出
        协议=来源['api'] if 'api' in 来源 and 来源['api'] is not None else None
        基址=来源['baseURL'] if 'baseURL' in 来源 and 来源['baseURL'] is not None else None
        模型列表=来源['models'] if 'models' in 来源 and 来源['models'] is not None else None
        覆盖=来源['modelOverrides'] if 'modelOverrides' in 来源 and 来源['modelOverrides'] is not None else None
        兼容=来源['compat'] if 'compat' in 来源 and 来源['compat'] is not None else None
        目录请求=目录路由请求(提供方,默认模态,默认窗口,默认上限,协议,基址,模型列表,覆盖,兼容)
        目录=None
        派爱提供方=None
        目录错误文=None
        #目录失败在延迟校验里收成诊断，严格模式继续抛
        try:
            目录=解析路由模型(目录请求,校验)
            if len(目录.模型错误)>0:
                目录错误文=next(iter(目录.模型错误.values()))
            点名凭证='apiKeyEnv' in 来源 and 来源['apiKeyEnv'] is not None
            规格=路由规格(提供方,展示名,目录.模型,点名凭证,协议,基址)
            派爱提供方=构建提供方(规格)
        except 目录错误 as 错误:
            if 校验=='strict':
                raise 错误
            目录错误文=str(错误) if 目录错误文 is None else 目录错误文
        其余=dict(来源)
        密钥引用=其余.pop('apiKeyEnv',None)
        其余.pop('retryPolicy',None)
        其余.pop('models',None)
        其余.pop('displayName',None)
        已解析={**其余,'provider':提供方,'displayName':展示名,'streamIdleTimeoutMs':空闲超时,'maxRequestImageBytes':最大请求图字节,'requestImagePixelBudget':请求图像素预算,'requestImageMaxBytes':请求图最大字节}
        if 密钥引用 is not None:
            已解析['apiKeyEnv']=凭证引用(密钥引用)
        if 'retryPolicy' in 来源:
            已解析['retryPolicy']=llm.解析重试政策(来源['retryPolicy'],'llm-pi-ai: provider "'+提供方+'" retryPolicy')
        else:
            已解析['retryPolicy']=llm.解析重试政策(None,'llm-pi-ai: provider "'+提供方+'" retryPolicy')
        if 'headers' in 其余 and 其余['headers'] is not None:
            已解析['headers']=dict(其余['headers'])
        if 'thinkingBudgets' in 其余 and 其余['thinkingBudgets'] is not None:
            已解析['thinkingBudgets']=dict(其余['thinkingBudgets'])
        已解析['configuredMaxTokens']=目录.配置上限 if 目录 is not None else {}
        已解析['modelErrors']=目录.模型错误 if 目录 is not None else {}
        if 派爱提供方 is not None:
            已解析['piProvider']=派爱提供方
        if 目录错误文 is not None:
            已解析['catalogError']=目录错误文
        已校验[提供方]=已解析
    return 已校验
