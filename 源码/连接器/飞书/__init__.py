'登记飞书 CLI 账号与打包入口技能'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...连接器.命令行账号 import 账号登记,命令行描述
from .可执行 import 程序名,解析可执行
from .账号 import 执行操作
from .展示 import 飞书包名,操作表,展示账号,飞书账号
from .技能 import 飞书技能提供方,入口路径
from . import 可执行,账号,展示,技能
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['飞书插件','可执行','账号','展示','技能']


@数据类(frozen=True)
class 飞书配置:
    'lark-cli 所在目录'
    程序目录:str|None


def 校验配置(数据:object=None)->飞书配置:
    if 数据 is None:
        数据={}
    if type(数据) is not dict:
        raise TypeError('feishu 配置必须是对象')
    目录=数据['binDir'] if 'binDir' in 数据 else None
    if 目录 is not None and (not isinstance(目录,str) or len(目录.strip())==0):
        raise ValueError('feishu：binDir 不得为空')
    return 飞书配置(目录)


class 飞书插件:
    '登记 CLI 账号与入口技能'
    依赖=['cliAccounts','skills']
    Config=校验配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        部署=校验配置(自身.配置值)
        可执行路径=解析可执行(部署.程序目录)
        上下文.cliAccounts.登记(账号登记(
            'feishu',飞书包名,
            命令行描述('Feishu',程序名,可执行路径),
            飞书账号('unchecked'),
            'check',('configuring','authorizing'),('feishu.cn','larksuite.com'),
            执行操作,操作表,展示账号,
        ))
        def 提供方(控制:object)->飞书技能提供方:
            return 飞书技能提供方(入口路径)
        上下文.skills.登记提供方(提供方)

default=飞书插件
