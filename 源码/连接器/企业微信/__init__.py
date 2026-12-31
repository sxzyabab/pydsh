'登记企业微信 CLI 账号与上游入口技能'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...连接器.命令行账号 import 账号登记,命令行描述
lazy from ...连接器.上游技能 import 上游技能登记
lazy from .目录 import 程序名,解析可执行
lazy from .账号 import 绑定执行
lazy from .展示 import 企业微信包名,操作表,展示账号,企业微信账号
lazy from .技能 import 入口路径,企业微信技能集
lazy from . import 目录,账号,展示,技能
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['企业微信插件','目录','账号','展示','技能']


class 企业微信配置(BaseModel):
    'wecom-cli 与上游指南目录。缺席的键取包内路径，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    程序目录:str|None=Field(None,alias='binDir',description='wecom-cli 所在目录')
    技能目录:str|None=Field(None,alias='skillsDir',description='上游指南技能目录')


class 企业微信插件:
    '登记入口技能与 CLI 授权'
    依赖=['cliAccounts','upstreamSkills']
    Config=企业微信配置

    def __init__(自身,上下文:上下文,配置值:企业微信配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记上游指南和 CLI 账号，技能状态变化时再发布'
        上下文=自身.上下文
        部署=自身.配置值
        可执行路径=解析可执行(部署.程序目录)
        指南=上下文.upstreamSkills.登记(上游技能登记(
            'wecom',入口路径,企业微信技能集,部署.技能目录,
        ))
        句柄=上下文.cliAccounts.登记(账号登记(
            'wecom',企业微信包名,
            命令行描述('WeCom',程序名,可执行路径,True),
            企业微信账号('unchecked',指南.状态()),
            'check',('authorizing',),('work.weixin.qq.com',),
            绑定执行(指南),操作表,展示账号,
        ))
        def 装()->object:
            def 同步(状态:object):
                账号=句柄.快照().账号
                句柄.发布(企业微信账号(账号.状态,状态,账号.机器人标识))
            return 指南.观察(同步)
        上下文.副作用(装,'wecom: guides')

default=企业微信插件
