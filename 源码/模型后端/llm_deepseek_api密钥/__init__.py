'为 deepseek-official 注册 API 密钥鉴权与模型发现。接口密钥来自凭据服务或启动环境'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..llm import 缺少凭证
lazy from ..llm import 密钥断言工具
lazy from ...工具.启动环境 import 启动环境工具
lazy from ..llm_deepseek import 深求装配工具
lazy from ..llm_deepseek import 深求适配器
lazy from ..llm_deepseek import 模型信息工具
lazy from ..llm_deepseek import 深求配置错误
lazy from .配置 import 配置,深求配置,适配器选项工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...凭据.凭据 import 凭证提供方
    from ..llm import 普通重试政策,始终重试政策

__all__=(
    '配置','llm_deepseek_api密钥插件',
    '提供方','适配器选项工具','深求配置错误',
)

提供方='deepseek-official'
提供方展示名='DeepSeek'

class llm_deepseek_api密钥插件:
    '加载插件：按请求解析 API 密钥并注册官方路由'
    依赖=['llm']
    Config=深求配置

    def __init__(自身,上下文:上下文,配置值:深求配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        原始配置=自身.配置值
        深求装配工具.准备深求设置(上下文)
        def 解析连接选项()->dict:
            '按请求解析连接事实与凭据引用'
            return 适配器选项工具.解析适配器选项(适配器选项工具.朴素选项(原始配置),启动环境工具.取启动环境(上下文))
        解析连接选项()
        def 解析接口密钥(连接:dict)->str:
            '按快照解析密钥；已组合 credentials 时优先走服务'
            引用=连接['apiKeyEnv']
            凭证:凭证提供方|None=上下文.获取服务('credentials')
            if 凭证 is not None:
                命中:object=凭证.解析(引用)
                if 命中 is not None:
                    return 密钥断言工具.断言可用密钥(命中.解析值,'llm-deepseek',引用)
            else:
                环境项=启动环境工具.取启动环境(上下文)[引用]
                if 环境项 is not None and len(环境项['value'])>0:
                    return 密钥断言工具.断言可用密钥(环境项['value'],'llm-deepseek',引用)
            raise 缺少凭证(
                f'llm-deepseek: 提供方路由 "{提供方}" 没有 API 密钥；请通过 credentials 服务存入 {引用}'
                f'（网页模型页会写入），或在启动环境中导出 {引用}',
            )
        def 解析鉴权(连接:dict)->dict:
            '把已解析密钥放进请求头'
            return {'headers':{'x-api-key':解析接口密钥(连接)}}
        def 发现模型(提供方名:str)->list:
            '缺凭证时目录为空，有凭证才通告配置模型'
            连接=解析连接选项()
            try:
                解析接口密钥(连接)
            except 缺少凭证:
                return []
            return [模型信息工具.目录模型信息(提供方名,模型) for 模型 in 连接['models']]
        钩子=深求装配工具.组装深求公共钩子(上下文)
        钩子['选项']=解析连接选项
        钩子['提供方名']='DeepSeek'
        钩子['解析鉴权']=解析鉴权
        钩子['发现模型']=发现模型
        适配器=深求适配器(钩子)
        def 获取重试政策()->普通重试政策|始终重试政策:
            '当前连接上的重试政策'
            return 解析连接选项()['retryPolicy']
        深求装配工具.绑定深求路由(上下文,提供方,提供方展示名,'llm-deepseek-api-key',适配器,获取重试政策)

default=llm_deepseek_api密钥插件
