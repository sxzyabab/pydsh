"""网络钩子运行时。规则是受信任的程序化处理，投递是线协议 dict。
规则抛出的失败只写日志，不影响同一投递的其余规则。
"""
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类, field as 字段
from ...依赖.cordis import 服务
if 仅类型检查:
    from ...依赖.cordis import 上下文
from ...模型后端.llm import 异常工具
from ...工具.值 import 快照json值
from .标识构造 import 网络钩子规则标识
from .会话 import 创建网络钩子会话
from .异常 import 网络钩子错误

__all__=['包名','网络钩子插件','网络钩子错误','网络钩子规则标识']

包名='@deepseek-ai/dsh-webhook'

def 快照投递(投递:dict)->object:
    '校验并分离一条投递。投递为线协议 dict'
    for 字段名 in ('kind','source','deliveryId'):
        if 字段名 not in 投递:
            raise TypeError(f'webhook 投递 {字段名} 必须是非空字符串')
        字段文本=投递[字段名]
        if (not isinstance(字段文本,str)) or 字段文本.strip()=='':
            raise TypeError(f'webhook 投递 {字段名} 必须是非空字符串')
    if 'receivedAt' not in 投递:
        raise TypeError('webhook 投递 receivedAt 必须是非负整数')
    收到于=投递['receivedAt']
    if isinstance(收到于,bool) or (not isinstance(收到于,int)) or 收到于<0:#bool 是 int 子类，先排除
        raise TypeError('webhook 投递 receivedAt 必须是非负整数')
    try:
        快照=快照json值(投递)
    except ValueError:
        raise TypeError('webhook 投递必须是无损 JSON') from None
    return 快照

@数据类(eq=False)
class 规则登记:
    '一条已登记规则及其在飞调用'
    规则:dict
    在飞:set=字段(default_factory=set)
    正在拆除:bool=False

class 网络钩子插件(服务):
    '按种类分发投递的规则运行时，注册为 webhookRuntime'
    依赖=['agents','agentDefaultModel','agentPresets','permissionPresets','sessionTitle','workspaceRegistry']

    def __init__(自身,上下文:上下文):
        '安装 webhookRuntime 服务'
        super().__init__(上下文,'webhookRuntime')
        自身._规则={}
        自身._自身上下文=上下文
        自身._正在关闭=False

        def 生命周期拆除():
            '关闭时摘掉全部规则，此后不再接受登记与投递'
            自身._正在关闭=True
            自身._等待全部规则拆除()

        上下文.副作用(生命周期拆除,'webhookRuntime.lifecycle()')

    def _等待全部规则拆除(自身):
        '摘掉全部规则登记'
        for 登记 in list(自身._规则.values()):
            自身._拆除登记(登记)

    def 登记(自身,规则:dict)->可调用:
        '登记一条受信任的程序化规则，返回拆除本条登记的拆除器。规则为 dict'
        #关闭中、空 id、空 kind 或没有 run 都拒绝
        if 自身._正在关闭:
            raise 网络钩子错误('webhook 运行时正在关闭')
        规则号=规则['id']
        if (not isinstance(规则号,str)) or 规则号.strip()=='':
            raise TypeError('webhook 规则 id 必须是非空字符串')
        种类=规则['kind']
        if (not isinstance(种类,str)) or 种类.strip()=='':
            raise TypeError(f'webhook 规则 "{规则号}" 的 kind 必须是非空字符串')
        if not callable(规则['run']):
            raise TypeError(f'webhook 规则 "{规则号}" 需要 run()')
        登记=规则登记(规则)

        #副作用里写入规则表；对外拆除可以重复调用
        def 挂上()->可调用:
            '写入规则表，拆除时摘掉'
            if 自身._正在关闭:
                raise 网络钩子错误('webhook 运行时正在关闭')
            if 规则号 in 自身._规则:
                raise 网络钩子错误(f'webhook 规则 "{规则号}" 已登记')
            自身._规则[规则号]=登记

            def 拆除():
                '摘掉本条登记'
                自身._拆除登记(登记)

            return 拆除

        自身.ctx.副作用(挂上,f'webhookRuntime.register({规则号})')

        def 对外拆除():
            '摘掉本条登记。重复调用无副作用'
            自身._拆除登记(登记)

        return 对外拆除

    def 分发(自身,投递:dict):
        '按种类跑匹配的规则。规则在本调用里跑完，不是转到后台'
        if 自身._正在关闭:
            raise 网络钩子错误('webhook 运行时正在关闭')
        快照=快照投递(投递)
        for 登记 in list(自身._规则.values()):
            if 登记.正在拆除 or 登记.规则['kind']!=快照['kind']:
                continue
            自身._启动调用(登记,快照)

    def _启动调用(自身,登记:规则登记,投递:dict):
        '跑一次规则调用。失败只记日志，规则自己决定要不要建会话'
        跟踪=object()
        登记.在飞.add(跟踪)
        try:
            请求=登记.规则['run'](投递)
            if 请求 is None:
                return
            创建网络钩子会话(自身._自身上下文,投递,登记.规则['id'],请求)
        except 网络钩子错误 as 错误:
            自身._自身上下文.日志.警告(_调用前缀(投递,登记.规则['id'])+f' 失败：{异常工具.错误链(错误)}')
        except TypeError as 错误:
            自身._自身上下文.日志.警告(_调用前缀(投递,登记.规则['id'])+f' 失败：{异常工具.错误链(错误)}')
        finally:
            登记.在飞.discard(跟踪)

    def _拆除登记(自身,登记:规则登记):
        '先把规则摘出名册，再放掉在飞的跟踪标记'
        if 登记.正在拆除:
            return
        登记.正在拆除=True
        自身._规则.pop(登记.规则['id'],None)
        登记.在飞.clear()

def _调用前缀(投递:dict,规则号:str)->str:
    '失败日志的定位前缀'
    return (f"webhook: provider={投递['kind']!r} source={投递['source']!r} "
            f"delivery={投递['deliveryId']!r} rule={规则号!r}")

default=网络钩子插件
