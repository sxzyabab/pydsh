'MCP 客户端桥接插件：连接外部 MCP 服务器，并以服务器限定公开名注册其工具到 tools 服务'
from __future__ import annotations
import re
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字符串字段,整数字段,数字字段,布尔字段,列表字段,字典字段,常量字段,复合类型字段
from ...内核.作用域 import 上下文作用域标签
from ...工具.超时 import 定时器延迟上限毫秒
from .连接 import 默认最大指令字节,默认重连策略,解析重连策略,启动连接
from .工具桥接 import 同步工具
from .异常 import MCP错误
from .服务器上下文 import 登记服务器上下文
from . import (
    传输,
    连接,
    工具桥接,
    服务器上下文,
    异常,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .连接 import 就绪结果

__all__=['mcp客户端插件','重连配置键','解析重连策略','启动连接']

默认工具调用超时毫秒=60000
服务器名模式=re.compile(r'^[A-Za-z0-9_-]{1,32}\Z',re.ASCII)
占用的服务器名={}#拥有者到已占用的服务器名集合

重连模式={
    'enabled':布尔字段(默认值=默认重连策略.启用),
    'initialDelayMs':数字字段(最小=1,最大=定时器延迟上限毫秒,默认值=默认重连策略.初始延迟毫秒),
    'maxDelayMs':数字字段(最小=1,最大=定时器延迟上限毫秒,默认值=默认重连策略.最大延迟毫秒),
    'maxAttempts':整数字段(最小=1,默认值=默认重连策略.最大尝试次数),
}

配置=复合类型字段(
    {#stdio 分支
        'transport':常量字段('stdio'),
        'serverName':字符串字段(可空=False,格式=服务器名模式),
        'command':字符串字段(可空=False),
        'args':列表字段(字符串字段(),默认值=[]),
        'env':字典字段(键值结构=(字符串字段(),字符串字段()),默认值={}),
        'cwd':字符串字段(默认值=''),
        'toolCallTimeoutMs':数字字段(默认值=默认工具调用超时毫秒),
        'failOnStartupError':布尔字段(默认值=False),
        'maxInstructionBytes':数字字段(最小=1,默认值=默认最大指令字节),
        'reconnect':重连模式,
    },
    {#streamable-http 分支
        'transport':常量字段('streamable-http'),
        'serverName':字符串字段(可空=False,格式=服务器名模式),
        'url':字符串字段(可空=False),
        'headers':字典字段(键值结构=(字符串字段(),字符串字段()),默认值={}),
        'toolCallTimeoutMs':数字字段(默认值=默认工具调用超时毫秒),
        'failOnStartupError':布尔字段(默认值=False),
        'maxInstructionBytes':数字字段(最小=1,默认值=默认最大指令字节),
        'reconnect':重连模式,
    },
)

class mcp客户端插件:
    '连接一台 MCP 服务器，并在激活前发布其初始工具世代。配置为 dict'
    依赖=['tools']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        服务器名=配置值['serverName']
        拥有者=上下文作用域标签.读取(上下文)
        if 拥有者 is None:
            拥有者=上下文.根
        重连原始=配置值['reconnect'] if 'reconnect' in 配置值 else None
        重连=解析重连策略(重连原始,f'mcp-client（{服务器名}）：reconnect')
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
        连接=启动连接(上下文,配置值,重连)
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
            if 结果.错误 is not None and 配置值['failOnStartupError']:
                错误=MCP错误(f'mcp-client（{服务器名}）：初次连接或工具同步失败')
                raise 错误 from 结果.错误
        结果=连接.就绪()#第一次连接尝试结束
        检查启动结果(结果)

default=mcp客户端插件
