'为 deepseek-account 注册账号令牌鉴权与模型发现。令牌来自账号服务。登录、配额与令牌无效按类型分辨，下面三个常量是失败块里的线上码'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 列举,目录,解析目录,配置
lazy from ..llm import 语言模型错误,需要登录,配额耗尽,账号配额耗尽,账号令牌无效
lazy from ...工具.启动环境 import 启动环境工具
lazy from ..llm_deepseek import 深求装配工具
lazy from ..llm_deepseek import 深求适配器
lazy from ..llm_deepseek import 模型信息工具
lazy from .配置 import 配置,深求配置,适配器选项工具#导入配置.py 的同时取到配置模式，包内四个 .py 都有入口
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...账号.deepseek账号 import deepseek账号
    from ..llm import 普通重试政策,始终重试政策

__all__=(
    '配置','llm_deepseek_账号插件',
    '提供方','账号配额耗尽码','登录需求码','令牌无效码',
)

提供方='deepseek-account'
账号配额耗尽码='ACCOUNT_QUOTA'
登录需求码='ACCOUNT_SIGN_IN_REQUIRED'
令牌无效码='ACCOUNT_TOKEN_INVALID'
提供方展示名='DeepSeek 账号'
失败快照键=('status','providerRetryAfterMs','requestId','offloadImages')#语言模型错误认的附加事实

class 账号失败策略:
    '把提供方失败按账号语义改写：配额改写成账号配额，401 改写成令牌无效并清除凭据'
    def __init__(自身,上下文:上下文):
        '保存账号服务的读取入口'
        自身.上下文=上下文

    def 改写(自身,错误:object,令牌:object)->object:
        '按类型与状态码分辨；不认识的原样交回'
        if isinstance(错误,配额耗尽):
            return 账号配额耗尽(错误.message,自身.拆出失败选项(错误.failure,错误))
        if not isinstance(错误,语言模型错误):
            return 错误
        if 'status' not in 错误.failure or 错误.failure['status']!=401:
            return 错误
        令牌无效错误=账号令牌无效(错误.message,自身.拆出失败选项(错误.failure,错误))
        账号:deepseek账号|None=自身.上下文.获取服务('deepseekAccount')
        if 账号 is not None:
            try:
                账号.拒绝令牌(令牌)
            except Exception as 清除错误:
                #清除失败不能盖住原来的推理失败
                自身.上下文.日志.警告(
                    f'llm-deepseek-account: 清除失效账号令牌失败：{type(清除错误).__name__}',
                )
        return 令牌无效错误

    @staticmethod
    def 拆出失败选项(失败快照:dict,原因:object)->dict:
        '把失败快照里的线路字段收成语言模型错误的附加项'
        选项={'cause':原因}
        for 失败键 in 失败快照键:
            if 失败键 in 失败快照:
                选项[失败键]=失败快照[失败键]
        return 选项

class 账号路由适配器(深求适配器):
    '账号路由：目录先鉴权；请求失败按账号语义改写'
    def __init__(自身,配置表:dict,解析鉴权:可调用,处理请求错误:可调用):
        '挂上鉴权与失败改写钩子'
        super().__init__(配置表)
        自身.解析鉴权=解析鉴权
        自身.处理请求错误=处理请求错误
        自身.本请求令牌=None

    def 提供方简介(自身,提供方:str)->dict:
        '展示名固定为账号路由'
        return {'id':提供方,'name':提供方展示名}

    def 列出模型(自身,提供方:str)->list:
        '未登录或目标不允许账号鉴权时目录为空'
        连接=自身.配置['选项']()
        try:
            自身.解析鉴权(连接)
        except 需要登录:
            return []
        return [模型信息工具.目录模型信息(提供方,模型) for 模型 in 连接['models']]

    def 请求(自身,选项:dict,连接:dict,活动:可调用):
        '先锁定本请求令牌，离开前改写可识别的账号失败'
        自身.本请求令牌=自身.解析鉴权(连接)
        try:
            try:
                yield from super().请求(选项,连接,活动)
            except Exception as 错误:
                raise 自身.处理请求错误(错误,自身.本请求令牌)
        finally:
            自身.本请求令牌=None

class llm_deepseek_账号插件:
    '加载插件：账号令牌鉴权，不回退到 API 密钥'
    依赖=['llm']
    Config=深求配置

    def __init__(自身,上下文:上下文,配置值:深求配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '解析一次连接事实以校验配置，再把鉴权与失败改写挂到账号路由上'
        上下文=自身.上下文
        原始配置=自身.配置值
        深求装配工具.准备深求设置(上下文)
        def 解析连接选项()->dict:
            '按请求解析连接事实'
            return 适配器选项工具.解析适配器选项(适配器选项工具.朴素选项(原始配置),启动环境工具.取启动环境(上下文))
        解析连接选项()
        def 解析鉴权(连接:dict)->object:
            '解析账号令牌；缺席则报登录需求'
            账号:deepseek账号|None=上下文.获取服务('deepseekAccount')
            令牌=None
            if 账号 is not None:
                令牌=账号.解析令牌(连接['baseURL'])
            if 令牌 is None:
                raise 需要登录(
                    '请登录 DeepSeek 以使用账号提供方。请求目标必须允许账号鉴权。',
                )
            return 令牌
        def 解析账号令牌(连接:dict)->object:
            '适配器钩子：优先本请求已锁定的令牌'
            if 适配器.本请求令牌 is not None:
                return 适配器.本请求令牌
            return 解析鉴权(连接)
        改写=账号失败策略(上下文)
        钩子=深求装配工具.组装深求公共钩子(上下文)
        钩子['选项']=解析连接选项
        钩子['解析账号令牌']=解析账号令牌
        适配器=账号路由适配器(钩子,解析鉴权,改写.改写)
        def 获取重试政策()->普通重试政策|始终重试政策:
            '当前连接上的重试政策'
            return 解析连接选项()['retryPolicy']
        深求装配工具.绑定深求路由(上下文,提供方,提供方展示名,'llm-deepseek-account',适配器,获取重试政策)

default=llm_deepseek_账号插件
