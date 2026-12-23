'向 llm 注册 DeepSeek 的 OpenAI 兼容路由，请求体与 llm_deepseek 的 Anthropic Messages 不共用。HTTP 与 SSE 交给 openai SDK，这里不用手写 anthropic-beta 和 file_id 传输。'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from . import (
    配置模式,
    序列化,
    翻译,
    适配器,
    异常,
)
from ...工具.启动环境 import 取启动环境#启动环境快照
from ...配置.配置 import json深度相等#政策比较
from ..llm import 缺少凭证
from ..llm import 密钥断言工具#凭证断言
from .适配器 import 深求开放适配器,开放钩子
from .配置模式 import 配置,连接事实解析器
from .异常 import 深求开放线路错误#本包失败
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...凭据.凭据 import 凭证提供方
    from .配置模式 import 开放连接

__all__=[
    '设置空间','提供方','llm_deepseek_openai插件',
    '配置','连接事实解析器','深求开放线路错误',
    '配置模式','序列化','翻译','适配器','异常',
]

设置空间='llm-deepseek-openai'
提供方='deepseek-openai'
展示名='DeepSeek（OpenAI 兼容）'


class llm_deepseek_openai插件:
    '加载插件：按请求解析连接事实并注册 OpenAI 兼容路由'
    依赖=['llm']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '解析连接事实、登记可配置提供方与适配器，并随政策变化就地替换路由'
        上下文=自身.上下文
        原始配置=自身.配置值
        if 原始配置 is None:
            原始配置={}

        def 选项()->开放连接:
            '按请求解析连接事实'
            return 连接事实解析器.解析(连接事实解析器.朴素选项(原始配置),取启动环境(上下文))
        选项()#加载时先校验一次，配置错当场暴露

        def 解析接口密钥(连接:开放连接)->str:
            '按快照解析密钥；已组合 credentials 时优先走服务'
            引用=连接.接口密钥环境
            凭证:凭证提供方|None=上下文.获取服务('credentials')
            if 凭证 is not None:
                命中:object=凭证.解析(引用)
                if 命中 is not None:
                    return 密钥断言工具.断言可用密钥(命中.解析值,'llm-deepseek-openai',引用)
            else:
                环境项=取启动环境(上下文)[引用]
                if 环境项 is not None and len(环境项['value'])>0:
                    return 密钥断言工具.断言可用密钥(环境项['value'],'llm-deepseek-openai',引用)
            raise 缺少凭证(
                f'llm-deepseek-openai: 提供方路由 "{提供方}" 没有 API 密钥；请通过 credentials 服务存入 {引用}'
                f'（网页模型页会写入），或在启动环境中导出 {引用}',
            )

        适配器对象=深求开放适配器(开放钩子(选项,解析接口密钥,展示名))
        上下文.llm.注册可配置提供方([
            {'provider':提供方,'displayName':展示名,'settingsNs':设置空间,'settingsPath':[]},
        ])
        登记=上下文.llm.注册适配器([提供方],适配器对象)
        登记过的政策=选项().重试政策

        def 确保登记事实():
            '政策变了则就地替换，避免先拆后挂的空窗'
            nonlocal 登记过的政策
            try:
                政策=选项().重试政策
            except 深求开放线路错误 as 错误:
                上下文.日志.警告(错误)
                return
            if json深度相等(政策,登记过的政策):
                return
            登记.替换([提供方])
            登记过的政策=政策
        上下文.监听('loader/volatile-update',确保登记事实)


default=llm_deepseek_openai插件
