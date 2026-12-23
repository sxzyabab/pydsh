'mcp 连接器的账号：连接方用 ctx.mcpAccounts 登记自己的 OAuth 服务器，插件页经 connectorAccounts 显示'
from __future__ import annotations
import uuid
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.cordis import 服务
from . import 异常,展示
from .异常 import mcp账号错误
from .展示 import 映射阶段
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','mcp账号插件','mcp账号注册表','mcp账号错误','服务器账号']

包名='@deepseek-ai/dsh-mcp-account'

运行中阶段表=('waiting-browser','starting','exchanging','committing')


class 服务器账号:
    '从 mcp 管理器读一条服务器的账号，并把它页面的操作转给管理器'
    def __init__(自身,上下文:上下文,服务器名:str):
        '管理器就是权威'
        自身.上下文=上下文
        自身.服务器名=服务器名
        自身.已结束=None
        自身.监听表=set()

    def snapshot(自身)->dict:
        '读一次视图：在途授权当操作，最近一次结束的当结果'
        账号=None
        for 视图 in 自身.上下文.mcpManager.列出():
            if 视图['name']==自身.服务器名:
                账号=视图
                break
        授权=None if 账号 is None or 'authorization' not in 账号 else 账号['authorization']
        if 授权 is None:
            视图={'account':账号}
            if 自身.已结束 is not None:
                视图['result']=自身.已结束
            return 视图
        阶段=授权['phase']
        if 阶段 in 运行中阶段表:
            操作={'id':授权['id'],'kind':'connect','phase':阶段,'cancellable':True}
            if 'authorizationUrl' in 授权:
                操作['authorizationUrl']=授权['authorizationUrl']
            return {'account':账号,'operation':操作}
        if 自身.已结束 is not None:
            return {'account':账号,'result':自身.已结束}
        结果={'id':授权['id'],'kind':'connect'}
        结果['outcome']='succeeded' if 阶段=='authorized' else 映射阶段(阶段)
        return {'account':账号,'result':结果}

    def observe(自身,监听:可调用)->可调用:
        '状态变化或页面操作结束后回调。返回停止器'
        自身.监听表.add(监听)
        def 状态变化(名:str):
            '只看本服务器'
            if 名==自身.服务器名:
                监听()
        def 挂()->可调用:
            '订阅管理器状态'
            return 自身.上下文.监听('mcp-manager/status',状态变化)
        停止=挂()
        def 移除():
            '卸下监听'
            自身.监听表.discard(监听)
            停止()
        return 移除

    def refresh(自身):
        '管理器每次变化都发布，没有要补做的检查'

    def start(自身,种类:str)->str:
        '开始一次页面操作，返回操作标识'
        if 种类=='connect':
            自身.已结束=None
            尝试=自身.上下文.mcpManager.开始授权(自身.服务器名)
            return 尝试['id']
        if 种类=='sign-out':
            自身.上下文.mcpManager.注销(自身.服务器名)
            return 自身._结束(种类)
        if 种类=='retry':
            自身.上下文.mcpManager.重启(自身.服务器名)
            return 自身._结束(种类)
        raise mcp账号错误(f'mcp账号：未知操作 {种类}')

    def cancel(自身,标识:object):
        '取消一次授权，管理器忽略别的标识'
        自身.上下文.mcpManager.取消授权(自身.服务器名,标识)

    def _结束(自身,种类:str)->str:
        '记下一次结束并通知'
        标识=str(uuid.uuid4())
        自身.已结束={'id':标识,'kind':种类,'outcome':'succeeded'}
        for 监听 in list(自身.监听表):
            监听()
        return 标识


class mcp账号注册表(服务):
    '把每个连接器的 mcp 服务器账号接进连接器账号注册表'
    依赖=['mcpManager','connectorAccounts']

    def __init__(自身,上下文:上下文):
        super().__init__(上下文,'mcpAccounts')
        自身._拥有者上下文=上下文

    def 登记(自身,登记项:dict)->可调用:
        '在连接器账号注册表里挂一份账号，返回拆除器。键是 mcp:<服务器>'
        服务器名=登记项['server']
        包名值=登记项['packageName']
        来源=服务器账号(自身._拥有者上下文,服务器名)
        return 自身._拥有者上下文.connectorAccounts.登记({
            'key':f'mcp:{服务器名}',
            'packageName':包名值,
            'source':{
                'snapshot':来源.snapshot,
                'observe':来源.observe,
                'refresh':来源.refresh,
                'start':来源.start,
                'cancel':来源.cancel,
            },
            'operations':登记项['operations'],
            'present':登记项['present'],
        })


class mcp账号插件:
    '挂上账号服务'
    依赖=['mcpManager','connectorAccounts']

    def __init__(自身,上下文:上下文,配置值:object=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        mcp账号注册表(自身.上下文)

default=mcp账号插件
