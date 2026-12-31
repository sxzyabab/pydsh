'带稳定、可供程序路由的 code 与链式 cause 的 Harness 错误基类'
from __future__ import annotations
lazy import re
lazy from ...依赖.工具 import 聚合错误
lazy from ...基础设施.通用工具 import 是否整值数,是否正有限数

__all__=(
    '上下文窗口溢出码','配额耗尽码','账户配额耗尽码','空响应码','非法凭证码','图片卸载必需码',
    'harness错误','异常工具',
    '语言模型错误','无适配器','缺少凭证','需要登录','配额耗尽','账号配额耗尽','账号令牌无效',
    '回放状态非法','需要卸载图片','不变量错误','永不错误','重试政策错误',
)

上下文窗口溢出码='CONTEXT_WINDOW_EXCEEDED'
配额耗尽码='QUOTA'
账户配额耗尽码='ACCOUNT_QUOTA'
空响应码='EMPTY_RESPONSE'
非法凭证码='INVALID_CREDENTIAL'
图片卸载必需码='IMAGE_OFFLOAD_REQUIRED'

结构化上下文溢出=re.compile(
    r'(?:^|[^a-z0-9])context[\s_-](?:length|window)[\s_-]'
    r'(?:exceed(?:ed|s)?|overflow(?:ed)?|limit[\s_-]exceeded)(?:$|[^a-z0-9])',
    re.I,
)
对上下文太大=re.compile(
    r'\b(?:request|prompt|input|messages?)\s+(?:is\s+|are\s+)?'
    r'too\s+(?:large|long)\s+for\s+(?:(?:this|the)\s+)?'
    r"(?:model(?:'s)?\s+)?context(?:\s+window)?\b",
    re.I,
)
超出模型上下文=re.compile(
    r'\b(?:input|prompt|request|messages?)\b.{0,40}'
    r'\b(?:exceed(?:s|ed)?|overflows?|is\s+larger\s+than)\b.{0,40}'
    r"\b(?:the\s+)?(?:model(?:'s)?\s+)?context(?:\s+(?:length|window))?\b",
    re.I,
)
最大上下文长度=re.compile(
    r'\b(?:maximum|max)(?:\s+(?:allowed|supported))?\s+context\s+(?:length|window)\b',
    re.I,
)
对模型太长=re.compile(
    r'\b(?:input|prompt|request)\s+(?:is\s+)?too\s+(?:long|large)\s+for\s+(?:this|the)\s+model\b',
    re.I,
)

class harness错误(Exception):
    '所有 Harness 错误的基类，携带稳定 code 与可选 cause'
    def __init__(自身,消息:str,码:str,选项:dict|None=None):
        '记下稳定 code，并把 cause 链到本错误'
        super().__init__(消息)
        自身.message=消息
        自身.code=码
        自身.name='HarnessError'
        原因=None
        if isinstance(选项,dict):
            原因=选项.get('cause')
        if 原因 is not None:
            自身.cause=原因
            自身.__cause__=原因

class 语言模型错误(harness错误):
    'LLM 相关失败的有类型错误'
    def __init__(自身,消息:str,码:str,选项:dict|None=None):
        '校验可序列化事实并冻结 failure'
        #说明和 code 必须是非空字符串，选项必须是映射
        if not isinstance(消息,str) or len(消息)==0:
            raise harness错误('语言模型错误的说明必须是非空字符串','INVALID_ERROR')
        if not isinstance(码,str) or len(码)==0:
            raise harness错误('语言模型错误的 code 必须是非空字符串','INVALID_ERROR')
        if 选项 is None:
            选项={}
        if not isinstance(选项,dict):
            raise harness错误('语言模型错误的选项必须是映射','INVALID_ERROR')
        #status、重试等待、requestId、卸载张数各自按类型拦住
        if 'status' in 选项:
            状态=选项['status']
            if not 是否整值数(状态) or 状态<100 or 状态>599:
                raise harness错误('语言模型错误的 status 必须是 100 到 599 的整数','INVALID_ERROR')
        if 'providerRetryAfterMs' in 选项:
            等待=选项['providerRetryAfterMs']
            if not 是否正有限数(等待):
                raise harness错误('语言模型错误的 providerRetryAfterMs 必须是正有限数','INVALID_ERROR')
        if 'requestId' in 选项:
            请求=选项['requestId']
            if not isinstance(请求,str) or len(请求)==0:
                raise harness错误('语言模型错误的 requestId 必须是非空字符串','INVALID_ERROR')
        if 'offloadImages' in 选项:
            卸载=选项['offloadImages']
            if not 是否整值数(卸载) or 卸载<=0:
                raise harness错误('语言模型错误的 offloadImages 必须是正整数','INVALID_ERROR')
        harness错误.__init__(自身,消息,码,选项)
        #通过后把可序列化事实冻进 failure
        自身.name='LlmError'
        事实={'message':消息,'code':码}
        if 'status' in 选项:
            事实['status']=选项['status']
        if 'providerRetryAfterMs' in 选项:
            事实['providerRetryAfterMs']=选项['providerRetryAfterMs']
        if 'requestId' in 选项:
            事实['requestId']=选项['requestId']
        if 'offloadImages' in 选项:
            事实['offloadImages']=选项['offloadImages']
        自身.failure=事实

class 无适配器(语言模型错误):
    '''这个提供方没有已注册的适配器。准备请求可以改用尚未绑定的提议。

    构造写入的 NO_ADAPTER 是失败块里的线上码。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定，调用方用类型分辨'
        super().__init__(消息,'NO_ADAPTER',选项)

class 缺少凭证(语言模型错误):
    '''没有可用的 API 密钥。列目录时当作空目录，真正发请求则失败。

    构造写入的 MISSING_CREDENTIAL 是失败块里的线上码。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定，调用方用类型分辨'
        super().__init__(消息,'MISSING_CREDENTIAL',选项)

class 需要登录(语言模型错误):
    '''账号提供方还没有登录。列目录时当作空目录。

    构造写入的 ACCOUNT_SIGN_IN_REQUIRED 是失败块里的线上码。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定，调用方用类型分辨'
        super().__init__(消息,'ACCOUNT_SIGN_IN_REQUIRED',选项)

class 配额耗尽(语言模型错误):
    '''提供方报告额度用尽。账号路由会把它改写成账号额度。

    线上码是配额耗尽码。重试政策读的是失败块里的这个码，不是类型名。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定，调用方用类型分辨'
        super().__init__(消息,配额耗尽码,选项)

class 账号配额耗尽(语言模型错误):
    '''账号令牌的额度用尽。

    构造写入的 ACCOUNT_QUOTA 是失败块与回合错误里的线上码。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定'
        super().__init__(消息,账户配额耗尽码,选项)

class 账号令牌无效(语言模型错误):
    '''账号令牌被提供方拒绝。

    构造写入的 ACCOUNT_TOKEN_INVALID 是失败块里的线上码。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定'
        super().__init__(消息,'ACCOUNT_TOKEN_INVALID',选项)

class 回放状态非法(语言模型错误):
    '''耐久回放信封对不上。调用方可以丢掉回放，改用提供方中立历史。

    构造写入的 INVALID_REPLAY_STATE 是失败块里的线上码。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定，调用方用类型分辨'
        super().__init__(消息,'INVALID_REPLAY_STATE',选项)

class 需要卸载图片(语言模型错误):
    '''请求图片超出预算。调用方先卸掉最旧的若干张再重试。

    构造写入的码是图片卸载必需码，张数在选项的 offloadImages。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定，张数随选项进入失败块'
        super().__init__(消息,图片卸载必需码,选项)

class 不变量错误(harness错误):
    '''监听器破坏了不变量。扇出必须原样重抛，不能记成普通监听失败。

    构造写入的 INVARIANT 仍是凭据扇出在认的线上码。'''
    def __init__(自身,消息:str,选项:dict|None=None):
        '线上码固定，范围外的扇出仍按这个码认出'
        super().__init__(消息,'INVARIANT',选项)

class 永不错误(ValueError):
    '封闭联合穷尽失败。继承 ValueError'

class 重试政策错误(ValueError):
    '重试政策配置校验失败。改配置就能过'

class 异常工具:
    '提供方错误措辞识别、错误链渲染与类型收窄的静态操作'
    @staticmethod
    def 是否上下文窗口溢出(细节:str)->bool:
        '识别 OpenAI 兼容提供方与库适配器使用的上下文溢出措辞'
        if 结构化上下文溢出.search(细节) is not None:
            return True
        if 最大上下文长度.search(细节) is not None:
            return True
        if 对上下文太大.search(细节) is not None:
            return True
        if 对模型太长.search(细节) is not None:
            return True
        return 超出模型上下文.search(细节) is not None

    @staticmethod
    def 是否配额耗尽(细节:str)->bool:
        '识别标识账户配额耗尽、而非瞬时请求速率限制的提供方措辞'
        if re.search(r'\binsufficient[\s_-]+(?:quota|balance|credits?)\b',细节,re.I) is not None:
            return True
        if re.search(r'\b(?:quota|usage[\s_-]+limit)[\s_-]+(?:exceeded|exhausted|reached)\b',细节,re.I) is not None:
            return True
        if re.search(r'\bexceed(?:ed|s)?[\s_-]+(?:(?:your|the)[\s_-]+)?(?:current[\s_-]+)?quota\b',细节,re.I) is not None:
            return True
        if re.search(r'\b(?:balance|credits?)[\s_-]+(?:exhausted|depleted)\b',细节,re.I) is not None:
            return True
        return re.search(r'\bout[\s_-]+of[\s_-]+(?:credits?|budget)\b',细节,re.I) is not None

    @staticmethod
    def 错误链(值:object)->str:
        '把抛出值连同完整 cause 链与聚合成员渲染出来'
        路径=set()

        def 渲染(当前:object)->str:
            '渲染一个节点。环只标当前递归路径，菱形共享的原因仍完整渲染'
            编号=id(当前)
            if 编号 in 路径:
                return '<循环原因>'
            路径.add(编号)
            try:
                if isinstance(当前,dict):
                    描述=当前.get('message')
                    if isinstance(描述,str):
                        return 描述
                    return str(当前)
                if not isinstance(当前,Exception):
                    return str(当前)
                消息=当前.message if isinstance(getattr(当前,'message',None),str) else ''
                if len(消息)==0:
                    if len(当前.args)>0 and isinstance(当前.args[0],str):
                        消息=当前.args[0]
                if len(消息)==0:
                    消息=当前.name if isinstance(getattr(当前,'name',None),str) else type(当前).__name__
                成员=''
                if isinstance(当前,聚合错误) and len(当前.errors)>0:
                    成员=' ['+'; '.join(渲染(成员错误) for 成员错误 in 当前.errors)+']'
                原因=当前.cause if getattr(当前,'cause',None) is not None else 当前.__cause__
                if 原因 is None:
                    原因文本=''
                else:
                    原因文本=渲染(原因)
                if len(原因文本)==0 or 原因文本==消息:
                    原因段=''
                else:
                    原因段=': '+原因文本
                return str(消息)+成员+原因段
            except Exception as 渲染错误:
                #诊断工具不能自己挡真相：至少把类型与原始值交出来
                try:
                    return '<渲染失败 '+type(渲染错误).__name__+'：'+repr(当前)[:200]+'>'
                except Exception:
                    return '<渲染失败 '+type(渲染错误).__name__+'：'+type(当前).__name__+'>'
            finally:
                路径.discard(编号)

        return 渲染(值)

    @staticmethod
    def 失败摘要(值:object)->str:
        '抛出值的一行调试摘要：异常带类名、errno、winerror 与登记过的失败阶段，其余只交消息文本'
        if not isinstance(值,Exception):
            if isinstance(值,dict):
                描述=值.get('message')
                if isinstance(描述,str):
                    return 描述
            return str(值)
        try:
            消息=str(值)
        except Exception:#__str__ 自己再抛时留下固定诊断，诊断工具不能再炸一次
            消息='无法打印的失败'
        片段=[type(值).__name__]
        错误号=getattr(值,'errno',None)
        if 错误号 is not None:
            片段.append('errno='+str(错误号))
        系统错误码=getattr(值,'winerror',None)
        if 系统错误码 is not None:
            片段.append('winerror='+str(系统错误码))
        阶段=getattr(值,'失败阶段',None)
        if isinstance(阶段,str) and len(阶段)>0:
            片段.append('阶段='+阶段)
        return '/'.join(片段)+': '+消息

    @staticmethod
    def 是否harness错误(值:object)->bool:
        '把任意抛出值收窄为 harness错误实例'
        return isinstance(值,harness错误)
