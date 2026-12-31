from __future__ import annotations
class 宿主运行器错误(Exception):
    '动态宿主运行器包的异常基类'

class 动态cordis错误(Exception):
    '动态 Cordis 运行器的异常基类'
    def __init__(自身,消息:str):
        'super 之外再记到 message 字段'
        super().__init__(消息)
        自身.message=消息

class 激活失败(动态cordis错误):
    '客户端送来或本进程做出的一次激活失败。原文是线协议字段'
    def __init__(自身,消息:str,原文:object=None):
        '原文留给 pluginRunId、stack 这些不参与分派的字段'
        super().__init__(消息)
        自身.原文=原文 or {}

class 插件缺席(动态cordis错误,LookupError):
    '点名的动态插件不在这个会话里'

class 包缺席(动态cordis错误,LookupError):
    '插件里没有这个包'

class 模式不对(动态cordis错误,ValueError):
    '这次 mode 不能用于插件当前的版本'

class 切换进行中(动态cordis错误):
    '这个插件已经有一路启动或审批还没结束'

class 插件未在运行(动态cordis错误):
    '没有活动运行。面板上这算已经停好'

class 运行已旧(动态cordis错误):
    '客户端拿着的激活已经不是当前运行'

class 方法没有(动态cordis错误,LookupError):
    '活动运行没有登记这个宿主方法'

class 处理出错(动态cordis错误):
    '宿主方法抛了。详情是回执里除码以外的字段'
    def __init__(自身,详情:object):
        '详情来自错误详情，至少有 message'
        消息=详情['message'] if type(详情) is dict and 'message' in 详情 and 详情['message'] else ''
        super().__init__(消息)
        自身.详情=详情

class 宿主半失败(激活失败):
    '宿主半没有激活起来'

class 客户端半失败(激活失败):
    '客户端半没有接上这次激活'

class 运行被拒绝(激活失败):
    '用户拒绝了这次激活，不要原样再请求'

class 传来的运行失败(激活失败):
    '客户端带来的其它失败。原因串要原样写回'
    def __init__(自身,原因:object,消息:str,原文:object=None):
        '原因是客户端原来的 reason，写回时不改'
        super().__init__(消息,原文)
        自身.原因=原因

_原因表=(
    (运行被拒绝,'rejected'),
    (宿主半失败,'host-half-failed'),
    (客户端半失败,'client-half-failed'),
    (插件缺席,'plugin-missing'),
    (包缺席,'package-missing'),
    (模式不对,'invalid-mode'),
    (切换进行中,'transition-in-flight'),
    (插件未在运行,'not-running'),
)

_调用表=(
    (插件未在运行,'plugin-not-running'),
    (运行已旧,'stale-run'),
    (方法没有,'method-not-found'),
    (处理出错,'handler-error'),
)

class 失败码工具:
    '把失败种类映射到线上 reason 与 code 字段'

    @staticmethod
    def 原因码(失败:object)->str:
        'reason 字段上的码。没登记的种类当场 KeyError'
        if isinstance(失败,传来的运行失败):
            return 失败.原因
        for 类型,码 in _原因表:
            if isinstance(失败,类型):
                return 码
        raise KeyError('没有登记 Cordis 原因：'+type(失败).__name__)

    @staticmethod
    def 调用码(失败:object)->str:
        '调用宿主方法时 code 字段上的码'
        for 类型,码 in _调用表:
            if isinstance(失败,类型):
                return 码
        raise KeyError('没有登记 Cordis 调用失败：'+type(失败).__name__)

class 原因结果:
    '一次失败回执。种类挂在失败上，同进程用类型判断'
    def __init__(自身,失败:object,键:str='reason'):
        '键是这条接口原来用的字段名，码值不改'
        自身.失败=失败
        自身.成功=False
        if type(失败) is 处理出错:
            体={}
            for 键名,取值 in 失败.详情.items():
                体[键名]=取值
        elif type(失败) in (激活失败,宿主半失败,客户端半失败,运行被拒绝,传来的运行失败,插件缺席) and type(失败.原文) is dict:
            体={}
            for 键名,取值 in 失败.原文.items():
                体[键名]=取值
        else:
            体={}
        体['ok']=False
        体[键]=失败码工具.原因码(失败) if 键=='reason' else 失败码工具.调用码(失败)
        体['message']=str(失败)
        自身.正文=体
        自身.消息=体['message']
        自身.原因=体[键]

    def 转字典(自身)->dict:
        '写成线上回执'
        结果={}
        for 键名,取值 in 自身.正文.items():
            结果[键名]=取值
        return 结果

class 决议工具:
    '把客户端决议收成原因结果或原样留下'

    @staticmethod
    def 解析决议(决议:object)->object:
        '客户端决议进进程后按处置归类。成功原样留下'
        if type(决议) is 原因结果:
            return 决议
        if type(决议) is not dict or ('ok' in 决议 and 决议['ok']):
            return 决议
        原因=决议['reason'] if 'reason' in 决议 else None
        消息=决议['message'] if 'message' in 决议 else (原因 or '')
        if 原因=='rejected':
            失败=运行被拒绝(消息,决议)
        elif 原因=='host-half-failed':
            失败=宿主半失败(消息,决议)
        elif 原因=='client-half-failed':
            失败=客户端半失败(消息,决议)
        elif 原因=='plugin-missing':
            失败=插件缺席(消息)
            失败.原文=决议
        else:
            失败=传来的运行失败(原因,消息,决议)
        return 原因结果(失败)
