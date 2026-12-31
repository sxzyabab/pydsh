'登记钉钉 dws 账号，并挂打包入口技能根'
from __future__ import annotations
lazy import os
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ...技能 import 技能_文件系统
lazy from ...连接器.命令行账号 import 账号登记,命令行描述
lazy from .发行 import 程序名,钉钉发行工具,dws发行
lazy from .账号 import 绑定执行
lazy from .展示 import 钉钉包名,操作表,展示账号,钉钉账号
lazy from . import 发行,账号,展示
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['钉钉插件','发行','账号','展示']

默认发布地址=[
    'https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli/releases/download',
    'https://gitee.com/dingtalk-real-ai/dingtalk-workspace-cli/releases/download',
]
默认超时=300000


class 钉钉配置(BaseModel):
    'dws 与技能目录，以及下载前缀。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    程序目录:str|None=Field(None,alias='binDir',description='dws 所在目录')
    技能目录:str|None=Field(None,alias='skillsDir',description='上游指南技能目录')
    发布地址:tuple[str,...]=Field(默认发布地址,alias='releaseUrls',min_length=1,description='按序尝试的下载前缀')
    超时毫秒:int=Field(默认超时,alias='releaseTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次下载的墙钟上限')

    @field_validator('发布地址')
    @classmethod
    def 核对发布地址(类,待验:tuple)->tuple:
        '每一项都要能拼下载地址'
        for 一项 in 待验:
            if not 一项.startswith('https://') or any(字符 in 一项 for 字符 in ' ?#@'):
                raise ValueError(f'releaseUrls: {一项} 不是 https 地址')
        return 待验


class 钉钉插件:
    '登记 dws 账号与文件系统技能根，并触发准备'
    依赖=['cliAccounts','skills']
    Config=钉钉配置

    def __init__(自身,上下文:上下文,配置值:钉钉配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记 dws 账号，并挂上技能根'
        上下文=自身.上下文
        部署=自身.配置值
        配置档=上下文.获取服务('profileContext',False) if hasattr(上下文,'获取服务') else None
        日志=上下文.日志 if hasattr(上下文,'日志') else None
        发行实例=dws发行({
            'binDir':部署.程序目录,
            'skillsDir':部署.技能目录,
            'releaseUrls':list(部署.发布地址),
            'releaseTimeoutMs':部署.超时毫秒,
            'profile':配置档,
        },日志)
        可执行=os.path.join(发行实例.目录,钉钉发行工具.可执行文件名())
        句柄=上下文.cliAccounts.登记(账号登记(
            'dingtalk',钉钉包名,
            命令行描述('DingTalk',程序名,可执行,True,发行实例.已安装),
            钉钉账号('unchecked'),
            'check',('downloading','authorizing'),('login.dingtalk.com',),
            绑定执行(发行实例),操作表,展示账号,
        ))
        上下文.plugin(技能_文件系统,{
            'providerName':'dingtalk',
            'includeDefaultRoots':False,
            'watch':True,
            'bundledSkillDir':发行实例.技能根,
        })
        句柄.刷新()
        发行实例.修剪()

default=钉钉插件
