'MCP 客户端桥接插件：连接外部 MCP 服务器，并以服务器限定公开名注册其工具到 tools 服务'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...内核.作用域 import 上下文作用域标签
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from .连接 import 默认最大指令字节,默认重连策略,连接工具
lazy from .工具桥接 import 同步工具
lazy from .异常 import MCP错误
lazy from .服务器上下文 import 登记服务器上下文
lazy from . import (
    传输,
    连接,
    工具桥接,
    服务器上下文,
    异常,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .连接 import 就绪结果

__all__=[
    'mcp客户端插件','重连配置','标准输入配置','流式http配置','MCP配置',
    '连接工具',
]

默认工具调用超时毫秒=60000
服务器名模式=re.compile(r'^[A-Za-z0-9_-]{1,32}\Z',re.ASCII)
占用的服务器名={}#拥有者到已占用的服务器名集合

class 重连配置(BaseModel):
    '断线后的重连退避。缺席的键取默认值'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    启用:bool=Field(默认重连策略.启用,alias='enabled',description='是否自动重连')
    初始延迟毫秒:int=Field(默认重连策略.初始延迟毫秒,alias='initialDelayMs',ge=1,le=定时器延迟上限毫秒,description='第一次重连前等多久')
    最大延迟毫秒:int=Field(默认重连策略.最大延迟毫秒,alias='maxDelayMs',ge=1,le=定时器延迟上限毫秒,description='退避的上限')
    最大尝试次数:int=Field(默认重连策略.最大尝试次数,alias='maxAttempts',ge=1,description='连续失败这么多次后放弃')


class 传输公共配置(BaseModel):
    '两条传输分支共有的服务器名、超时与说明上限'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    服务器名:str=Field(alias='serverName',description='工具名里的服务器限定名')
    工具调用超时毫秒:int=Field(默认工具调用超时毫秒,alias='toolCallTimeoutMs',description='一次工具调用的墙钟上限')
    启动失败即报错:bool=Field(False,alias='failOnStartupError',description='首次连接或同步失败时让启动失败')
    最大指令字节:int=Field(默认最大指令字节,alias='maxInstructionBytes',ge=1,description='服务器说明的字节上限')
    重连:重连配置=Field(default_factory=重连配置,alias='reconnect',description='断线后的重连退避')

    @field_validator('服务器名')
    @classmethod
    def 核对服务器名(类,待验:str)->str:
        '1 到 32 位的字母、数字、下划线或连字符'
        if 服务器名模式.fullmatch(待验) is None:
            raise ValueError('serverName 必须是 1 到 32 位的字母、数字、下划线或连字符')
        return 待验


class 标准输入配置(传输公共配置):
    'stdio 传输：拉起一条子进程说 JSON-RPC'
    传输:Literal['stdio']=Field('stdio',alias='transport',description='stdio')
    命令:str=Field(alias='command',min_length=1,description='要拉起的命令')
    参数:tuple[str,...]=Field((),alias='args',description='命令的启动参数')
    环境:dict[str,str]=Field(default_factory=dict,alias='env',description='叠加到擦洗后环境上的变量')
    工作目录:str=Field('',alias='cwd',description='子进程工作目录，空串表示不设')


class 流式http配置(传输公共配置):
    'streamable-http 传输：直接连一个 HTTP 端点'
    传输:Literal['streamable-http']=Field('streamable-http',alias='transport',description='streamable-http')
    网址:str=Field(alias='url',min_length=1,description='MCP 端点地址')
    请求头:dict[str,str]=Field(default_factory=dict,alias='headers',description='附加请求头')


MCP配置=Annotated[标准输入配置|流式http配置,Field(discriminator='transport')]


class mcp客户端插件:
    '连接一台 MCP 服务器，并在激活前发布其初始工具世代'
    依赖=['tools']
    Config=MCP配置

    def __init__(自身,上下文:上下文,配置值:标准输入配置|流式http配置):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        服务器名=配置值.服务器名
        拥有者=上下文作用域标签.读取(上下文)
        if 拥有者 is None:
            拥有者=上下文.根
        重连=连接工具.解析重连策略(配置值.重连.model_dump(by_alias=True),f'mcp-client（{服务器名}）：reconnect')
        def 预留名()->可调用:
            '重复的 serverName 在加载时让本实例失败'
            if 拥有者 not in 占用的服务器名:
                占用的服务器名[拥有者]=set()
            占用名集=占用的服务器名[拥有者]
            if 服务器名 in 占用名集:
                raise MCP错误(f'mcp-client：serverName「{服务器名}」已被另一个 mcp-client 占用，请在 cordis.yml 里换成不重复的名字')
            占用名集.add(服务器名)
            def 释放():
                占用名集.discard(服务器名)
                if len(占用名集)==0 and 拥有者 in 占用的服务器名 and 占用的服务器名[拥有者] is 占用名集:
                    占用的服务器名.pop(拥有者,None)
            return 释放
        上下文.副作用(预留名,'mcp-client.serverName')
        连接=连接工具.启动连接(上下文,配置值,重连)
        登记服务器上下文(上下文,服务器名,连接)
        停止中=None
        def 拆除():
            '关掉连接并卸工具'
            nonlocal 停止中
            if 停止中 is None:
                停止中=连接.拆除()
            return 停止中
        def 卸载时拆除(纤程对象:object):
            'Cordis 在未完成的 apply 之前宣布卸载时先关传输'
            if 纤程对象 is not 上下文.纤程 or 纤程对象.编号 is not None:
                return
            return 拆除()
        上下文.监听('internal/plugin',卸载时拆除,{'全局':True})
        def 装连接()->可调用:
            '注册连接拆除'
            return 拆除
        上下文.副作用(装连接,'mcp-client.connection')
        def 检查启动结果(结果:就绪结果):
            '首次连接与工具同步落定后，failOnStartupError 为真且有错误则让启动失败'
            if 结果.错误 is not None and 配置值.启动失败即报错:
                错误=MCP错误(f'mcp-client（{服务器名}）：初次连接或工具同步失败')
                raise 错误 from 结果.错误
        结果=连接.就绪()#第一次连接尝试结束
        检查启动结果(结果)

default=mcp客户端插件
