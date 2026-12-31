'连接器账号界面：CLI 应用插件与 mcp 连接器把账号登记到宿主注册表，插件页经本服务跟随'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .异常 import 连接器账号错误
lazy from .展示 import 连接器账号展示工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','连接器账号入口插件','连接器账号注册表','连接器账号错误','变化事件']

包名='@deepseek-ai/dsh-client-ui-connector-account'
变化事件='connector-accounts/changed'


class 连接器账号注册表(服务):
    '持有已登记账号，并作为插件页的唯一入口。浏览器永远学不到账号怎么连'
    依赖=[]

    def __init__(自身,上下文:上下文):
        '以 connectorAccounts 登记服务'
        super().__init__(上下文,'connectorAccounts')
        自身._账号表={}#键 → 已登记记录
        自身._已关闭=False
        def 登记关闭()->可调用:
            '卸下时关掉跟随'
            def 清理():
                '标记关闭，跟随者据此重读'
                自身._已关闭=True
                自身.变了()
            return 清理
        自身.ctx.副作用(登记关闭,'connectorAccounts: registry disposed')

    def 变了(自身):
        '一次写入广播一次，跟随者收到后自己重读'
        自身.ctx.广播(变化事件)

    def 登记(自身,键:str,包名值:str|None,操作表:list,展示:可调用,
             快照:可调用,观察:可调用,刷新:可调用,开始:可调用,取消:可调用)->可调用:
        '把一份账号挂到插件页，返回幂等拆除器。键或包重名时拒绝'
        if 自身._已关闭:
            raise 连接器账号错误('connectorAccounts 已经关闭')
        if 键 in 自身._账号表:
            raise 连接器账号错误(f'connectorAccounts：{键} 已经登记')
        if 包名值 is not None:
            for 已有 in 自身._账号表.values():
                if 已有['packageName']==包名值:
                    raise 连接器账号错误(f'connectorAccounts：{包名值} 已经有一个账号')
        记录=连接器账号展示工具.组装条目(键,包名值,操作表,展示,快照,刷新,开始,取消)
        自身._账号表[键]=记录
        停止=观察(自身.变了)
        自身.变了()
        状态={'有效':True}
        def 拆除():
            '撤销这一份账号'
            if not 状态['有效']:
                return
            状态['有效']=False
            停止()
            del 自身._账号表[键]
            自身.变了()
        return 拆除

    def watch(自身)->dict:
        '读当前全部账号。插件页每次读都拿到完整一份'
        自身._断言开着()
        for 记录 in 自身._账号表.values():
            记录['refresh']()
        return {'accounts':[记录['entry']() for 记录 in 自身._账号表.values()]}

    def start(自身,条目键:object,操作:object)->object:
        '开始一次账号页面操作，返回操作标识'
        记录=自身._账号(条目键)
        return 记录['start'](操作)

    def cancel(自身,条目键:object,操作标识:object)->object:
        '取消一次在途操作，等它落定'
        记录=自身._账号(条目键)
        return 记录['cancel'](操作标识)

    def _账号(自身,条目键:object)->dict:
        '取已登记记录，否则抛错'
        记录=自身._账号表.get(条目键)
        if 记录 is None:
            raise 连接器账号错误(f'connectorAccounts：{条目键} 还没有登记')
        return 记录

    def _断言开着(自身):
        '已关闭时拒绝'
        if 自身._已关闭:
            raise 连接器账号错误('connectorAccounts 已经关闭')


class 连接器账号入口插件:
    '挂上账号注册表。页面那一半由客户端负责'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '按服务基类登记 connectorAccounts。服务与纤程生命周期一致，卸载时自动注销'
        上下文=自身.上下文
        连接器账号注册表(上下文)

default=连接器账号入口插件
