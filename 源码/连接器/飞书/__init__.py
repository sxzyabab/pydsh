'登记飞书 CLI 账号与打包入口技能'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...连接器.命令行账号 import 账号登记,命令行描述
lazy from .可执行 import 程序名,解析可执行
lazy from .账号 import 执行操作
lazy from .展示 import 飞书包名,操作表,展示账号,飞书账号
lazy from .技能 import 飞书技能库,入口路径
lazy from . import 可执行,账号,展示,技能
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['飞书插件','可执行','账号','展示','技能']


class 飞书配置(BaseModel):
    'lark-cli 所在目录。缺席表示按包内路径解析'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    程序目录:str|None=Field(None,alias='binDir',description='lark-cli 所在目录')


class 飞书插件:
    '登记 CLI 账号与入口技能'
    依赖=['cliAccounts','skills']
    Config=飞书配置

    def __init__(自身,上下文:上下文,配置值:飞书配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        可执行路径=解析可执行(自身.配置值.程序目录)
        上下文.cliAccounts.登记(账号登记(
            'feishu',飞书包名,
            命令行描述('Feishu',程序名,可执行路径),
            飞书账号('unchecked'),
            'check',('configuring','authorizing'),('feishu.cn','larksuite.com'),
            执行操作,操作表,展示账号,
        ))
        def 来源(使失效:object)->飞书技能库:
            return 飞书技能库(入口路径)
        上下文.skills.登记来源(来源)

default=飞书插件
