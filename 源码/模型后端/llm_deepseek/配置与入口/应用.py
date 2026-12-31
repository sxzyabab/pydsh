from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...llm import 缺少凭证,重试政策错误
lazy from ...llm import 密钥断言工具,附件引用工具
lazy from ....工具.启动环境 import 启动环境工具
lazy from ....身份.匿名用户id import 匿名用户id工具
lazy from ....配置.配置 import json工具,页面策略
lazy from ..异常 import 深求配置错误
lazy from .配置 import 配置,深求配置,适配器选项工具
lazy from ..线路.适配器 import 深求适配器
lazy from ..线路.请求扩展 import 扩展准备结果
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....附件.附件 import 附件插件
    from ....文件系统.文件系统 import 文件系统
    from ....凭据.凭据 import 凭证提供方
    from ....账号.deepseek账号 import deepseek账号
    from ...llm import 普通重试政策,始终重试政策
    from ..线路.适配器 import 回放降级细节,扩展省略细节,扩展未接纳细节

__all__=[
    '设置空间','提供方',
    '深求装配工具','llm_deepseek插件',
]

设置空间='llm-deepseek'
提供方='deepseek-official'

class 深求装配工具:
    '深求插件共用的设置关闭、公共钩子与路由绑定'
    @staticmethod
    def 准备深求设置(上下文:上下文):
        '本纤程关闭 settings 自动写入'
        def 关闭设置自动(子上下文:上下文):
            '把 auto:false 绑到本插件纤程'
            def 挂配置()->object:
                '关闭自动写入'
                return 子上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
            子上下文.副作用(挂配置)
        上下文.依赖启动(['settings'],关闭设置自动)

    @staticmethod
    def 组装深求公共钩子(上下文:上下文)->dict:
        '用户标识、附件、图片访问、扩展准备，以及只警告一次的诊断'
        用户标识=None
        def 解析用户标识()->str:
            '首次签发后复用'
            nonlocal 用户标识
            if 用户标识 is None:
                用户标识=匿名用户id工具.获取或创建匿名用户id()
            return 用户标识
        def 解析附件()->附件插件|None:
            '当前附件仓；缺席对纯文本合法'
            return 上下文.获取服务('attachments')
        def 解析图片访问(附件仓:附件插件,引用:dict)->dict|None:
            '把附件仓上的宿主路径桥进已挂载的工具执行世界'
            文件系统:文件系统|None=上下文.获取服务('fs')
            def 映射宿主路径(宿主路径:str)->str|None:
                '宿主对象位置到进程路径'
                if 文件系统 is None:
                    return None
                return 文件系统.宿主路径转进程路径(宿主路径)
            return 附件引用工具.解析图片附件访问(附件仓,映射宿主路径,引用)
        def 准备扩展(请求:dict)->扩展准备结果:
            '准备插件贡献字段；没有注册表时接纳为空操作'
            扩展=上下文.获取服务('deepseekLlmApiExtensions')
            if 扩展 is None:
                def 接纳():
                    '无贡献'
                    return None
                return 扩展准备结果({},接纳)
            return 扩展.准备(请求)
        def 只警告一次(见过的键:set,警告键:str,消息:str):
            '同一键只记一次'
            if 警告键 in 见过的键:
                return
            见过的键.add(警告键)
            上下文.日志.警告(消息)
        降级过的键=set()
        def 回放降级(细节:回放降级细节):
            '同一路由与原因只警告一次，不暴露耐久内容或签名'
            路由=f"{细节.提供方}/{细节.模型}"
            只警告一次(
                降级过的键,f"{路由}\0{细节.原因}",
                f"llm-deepseek: 助手历史的消息回放不可用，路由 {路由} 改为发送提供方中立内容（{细节.原因}）",
            )
        省略过的路由=set()
        def 扩展被省略(细节:扩展省略细节):
            '同一路由的扩展序列化失败只警告一次'
            路由=f"{细节.提供方}/{细节.模型}"
            字段=', '.join(细节.字段)
            只警告一次(
                省略过的路由,路由,
                f"llm-deepseek: 路由 {路由} 的扩展字段 {字段} 序列化失败，本次不发送这些字段：{type(细节.错误).__name__}",
            )
        未接纳过的路由=set()
        def 扩展未接纳(细节:扩展未接纳细节):
            '同一路由的扩展接纳失败只警告一次'
            路由=f"{细节.提供方}/{细节.模型}"
            只警告一次(
                未接纳过的路由,路由,
                f"llm-deepseek: 路由 {路由} 的扩展接纳失败，贡献方将在下次请求重发：{type(细节.错误).__name__}",
            )
        return {
            '解析用户标识':解析用户标识,
            '解析附件':解析附件,
            '解析图片访问':解析图片访问,
            '准备扩展':准备扩展,
            '回放降级':回放降级,
            '扩展被省略':扩展被省略,
            '扩展未接纳':扩展未接纳,
        }

    @staticmethod
    def 绑定深求路由(上下文:上下文,路由提供方:str,展示名:str,设置空间默认:str,适配器:深求适配器,获取政策:可调用):
        '登记可配置提供方与适配器。政策变化时整段替换路由'
        入口=上下文.纤程.插件配置
        设置命名=设置空间默认
        if 入口 is not None:
            设置命名=入口.选项['id']
        上下文.llm.注册可配置提供方([
            {'provider':路由提供方,'displayName':展示名,'settingsNs':设置命名,'settingsPath':[]},
        ])
        登记=上下文.llm.注册适配器([路由提供方],适配器)
        登记过的政策=获取政策()
        def 确保登记事实():
            '政策变了则就地替换'
            nonlocal 登记过的政策
            try:
                政策=获取政策()
            except (深求配置错误,重试政策错误) as 错误:
                上下文.日志.警告(错误)
                return
            if json工具.json深度相等(政策,登记过的政策):
                return
            登记.替换([路由提供方])
            登记过的政策=政策
        上下文.监听('loader/volatile-update',确保登记事实)

class llm_deepseek插件:
    '加载插件：按请求解析连接事实并注册路由'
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
        def 选项()->dict:
            '按请求解析连接事实'
            return 适配器选项工具.解析适配器选项(适配器选项工具.朴素选项(原始配置),启动环境工具.取启动环境(上下文))
        选项()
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
        def 解析账号令牌(连接:dict)->str|None:
            '仅官方端点解析账号令牌'
            账号:deepseek账号|None=上下文.获取服务('deepseekAccount')
            if 账号 is None:
                return None
            return 账号.解析令牌(连接['baseURL'])
        钩子=深求装配工具.组装深求公共钩子(上下文)
        钩子['选项']=选项
        钩子['解析接口密钥']=解析接口密钥
        钩子['解析账号令牌']=解析账号令牌
        适配器=深求适配器(钩子)
        def 获取政策()->普通重试政策|始终重试政策:
            '当前连接上的重试政策'
            return 选项()['retryPolicy']
        深求装配工具.绑定深求路由(上下文,提供方,'DeepSeek',设置空间,适配器,获取政策)

default=llm_deepseek插件
