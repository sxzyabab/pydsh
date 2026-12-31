'CLI 应用插件的账号服务：登记第三方 CLI、串行跑账号操作、在插件页展示'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from .异常 import 命令行账号错误
lazy from .执行器 import 命令执行器
lazy from .上下文 import 登记路径上下文,命令行描述
lazy from .运行时 import (
    账号运行时,失败细节,登记句柄,账号视图,账号视图从边界,
    页面操作,页面确认,页面按钮,页面注释,页面失败,展示块,运行选项,
)
lazy from . import 异常,执行器,上下文,运行时
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .运行时 import 账号运行时

__all__=[
    '命令行账号插件','命令行账号服务','命令行账号错误',
    '失败细节','执行器','上下文','运行时',
    '命令行账号配置','账号登记','命令行描述','登记句柄',
    '页面操作','页面确认','页面按钮','页面注释','页面失败','展示块','运行选项',
    '账号视图',
]

默认超时=30000


class 命令行账号配置(BaseModel):
    '所有已登记 CLI 共用的命令时限。缺席取默认，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    命令超时毫秒:int=Field(默认超时,alias='commandTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次 CLI 命令的墙钟上限')


@数据类(frozen=True)
class 账号登记:
    '一个插件交给命令行账号服务的登记'
    名称:str
    包名:str
    命令行:命令行描述
    账号:object
    检查:str
    可取消:tuple
    授权宿主:tuple
    执行:object
    操作:tuple
    展示:object


class 命令行账号服务(服务):
    '持有各插件登记的 CLI 路径与账号操作'
    依赖=['subprocess','systemPrompt']
    Config=命令行账号配置

    def __init__(自身,上下文:上下文,配置值:命令行账号配置):
        super().__init__(上下文,'cliAccounts')
        自身.配置=配置值
        自身._拥有者=上下文

    def 登记(自身,登记项:账号登记)->登记句柄:
        '登记一个插件的 CLI 与账号'
        调用方=自身._拥有者
        执行=命令执行器(登记项.命令行.程序,登记项.命令行.可执行,自身.配置.命令超时毫秒)
        日志=调用方.日志 if hasattr(调用方,'日志') else None
        运行=账号运行时(
            登记项.名称,登记项.账号,登记项.检查,登记项.可取消,登记项.授权宿主,
            登记项.执行,执行,日志,
        )
        def 展示(视图字典:dict)->dict:
            视图=账号视图从边界(视图字典)
            显示=登记项.展示(视图)
            if 视图.结果 is None or 视图.结果.失败 is None:
                return 显示.转字典()
            if 显示.失败 is None:
                return 显示.转字典()
            详情=失败细节(视图.结果.失败)
            return 显示.带失败详情(详情).转字典()
        def 装()->可调用:
            拆路径=登记路径上下文(调用方,登记项.名称+':cli',登记项.命令行)
            def 拆运行():
                运行.拆除()
            def 挂页(作用域:上下文):
                def 装页()->object:
                    return 作用域.connectorAccounts.登记(
                        登记项.包名,
                        登记项.包名,
                        [一项.转字典() for 一项 in 登记项.操作],
                        展示,
                        自身._快照字典(运行),
                        运行.观察,
                        运行.刷新,
                        运行.开始,
                        运行.取消,
                    )
                作用域.副作用(装页,登记项.名称+': Plugins page account')
            页=调用方.inject(['connectorAccounts'],挂页)
            def 拆():
                if hasattr(页,'dispose'):
                    页.dispose()
                elif callable(页):
                    页()
                拆运行()
                拆路径()
            return 拆
        拆除=调用方.副作用(装,'cliAccounts.register('+登记项.名称+')')
        def 句柄拆除():
            拆除()
        return 登记句柄(运行.快照,运行.发布,运行.刷新,句柄拆除)

    def _快照字典(自身,运行:账号运行时)->可调用:
        '连接器账号边界要字典快照'
        def 快照()->dict:
            return 运行.快照().转字典()
        return 快照

class 命令行账号插件:
    '挂上命令行账号服务'
    依赖=['subprocess','systemPrompt']
    Config=命令行账号配置

    def __init__(自身,上下文:上下文,配置值:命令行账号配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        命令行账号服务(自身.上下文,自身.配置值)

default=命令行账号插件
