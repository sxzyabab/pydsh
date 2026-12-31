from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...依赖.cordis import 服务
lazy from ...内核.作用域 import 作用域 as 作用域类型,上下文作用域标签,具名条目,作用域层集
lazy from .资源工具登记 import 登记资源工具
lazy from .异常 import mcp资源错误
lazy from . import (
    渲染,
    资源工具登记,
    异常,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文


__all__=['mcp资源错误','mcp资源运行时']


@数据类
class 资源层:
    '一层作用域内的资源提供方，以及这一层自己持有的资源工具拆除器'
    服务器:具名条目
    拆除工具:object=None

    @staticmethod
    def 新建()->资源层:
        '建一层空服务器表。重名诊断跟着层走，不跨层共用'
        def 重复(名:str)->mcp资源错误:
            '构造重复登记错误'
            return mcp资源错误(f'MCP 资源服务器「{名}」在这个作用域里已经登记过了')
        return 资源层(具名条目(重复))

    def __bool__(自身)->bool:
        '本层是否还有提供方'
        return bool(自身.服务器)

class mcp资源运行时(服务):
    '作用域资源访问加上三个共享工具'
    依赖=['tools']
    def __init__(自身,上下文:上下文):
        '登记为 mcpResources，并挂服务器名提示词'
        super().__init__(上下文,'mcpResources')
        def 建层(键:object)->资源层:
            return 资源层.新建()
        def 无通知():
            '层集要求可调用的变更通知，本服务不发事件'
            return None
        自身.层集=作用域层集(建层,无通知)
        自身.自身上下文=上下文
        def 挂提示(内上下文:上下文):
            '按调用方作用域列出服务器名'
            def 文案(载荷:dict)->str:
                '拼服务器名列表'
                作用域=载荷['scope'] if 'scope' in 载荷 else None
                def 挑服务器(资源层:资源层)->具名条目:
                    return 资源层.服务器
                名称表=sorted(自身.层集.合并(作用域,挑服务器).keys())
                if len(名称表)==0:
                    return ''
                return ('## MCP 资源服务器\n\n'
                    +'使用 list_mcp_resources、list_mcp_resource_templates 或 read_mcp_resource，并把下列名称之一'
                    +'作为 server 参数：'+紧凑json编码(名称表)+'。')
            内上下文.systemPrompt.段落(
                'mcp-resource-servers',
                内上下文.systemPrompt.获取段落顺序('MCP_SERVERS'),
                文案,
                插值=False,
            )
        上下文.依赖启动(['systemPrompt'],挂提示)
    def 登记服务器(自身,服务器:str,提供方:object)->object:
        '登记一台服务器，并在该作用域有提供方时暴露资源工具'
        上下文=自身.所属上下文
        作用域=上下文作用域标签.读取(上下文)
        def 执行体():
            '先挂工具拆除再挂提供方'
            拆除工具=None
            def 延后拆除():
                '工具消失同步'
                nonlocal 拆除工具
                if 拆除工具 is not None:
                    拆除工具()
            yield 延后拆除
            def 动作(资源层:资源层)->可调用:
                '插入提供方；首个提供方登记工具'
                首次=not 资源层.服务器
                撤销=资源层.服务器.插入(服务器,提供方)
                try:
                    if 首次:
                        资源层.拆除工具=自身.登记工具(作用域)
                except mcp资源错误:
                    撤销()
                    raise
                def 拆除():
                    '撤销插入；层空则拆除工具'
                    nonlocal 拆除工具
                    撤销()
                    if not 资源层.服务器:
                        拆除工具=资源层.拆除工具
                return 拆除
            yield 自身.层集.副作用(上下文,动作,{'标签':'mcpResources.provider('+服务器+')'})
        return 上下文.副作用(执行体,'mcpResources.register('+服务器+')')
    def 登记工具(自身,作用域:object)->object:
        '独立于配置服务器插件拥有一份作用域的工具'
        上下文=自身.自身上下文
        def 执行体():
            '可选铸造作用域后登记工具'
            工具上下文=上下文
            if 作用域 is not None:
                铸成的作用域=作用域类型.创建(上下文,作用域)
                yield 铸成的作用域.原始拆除
                工具上下文=铸成的作用域.上下文
            def 请求(服务器:str,请求体:dict,执行:object)->object:
                '解析调用方可见服务器'
                return 自身.请求(服务器,请求体,执行)
            yield 登记资源工具(工具上下文,请求)
        return 上下文.副作用(执行体,'mcpResources.tools')
    def 请求(自身,服务器:str,请求体:dict,执行:object)->object:
        '在开始任何网络操作前解析调用方可见服务器'
        def 挑服务器(资源层:资源层)->具名条目:
            return 资源层.服务器
        智能体=执行.智能体
        提供方=自身.层集.合并(智能体,挑服务器)
        if 服务器 not in 提供方:
            raise mcp资源错误(f'MCP 资源服务器「{服务器}」在这个智能体的作用域里不可用')
        return 提供方[服务器].请求(请求体,执行)

default=mcp资源运行时
