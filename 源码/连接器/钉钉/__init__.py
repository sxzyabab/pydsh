'登记钉钉 dws 账号，并挂打包入口技能根'
from __future__ import annotations
import os
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...工具.超时 import 定时器延迟上限毫秒
from ...基础设施.通用工具 import 是否整值数
from ...技能 import 技能_文件系统
from ...连接器.命令行账号 import 账号登记,命令行描述
from .发行 import 程序名,可执行文件名,dws发行
from .账号 import 绑定执行
from .展示 import 钉钉包名,操作表,展示账号,钉钉账号
from . import 发行,账号,展示
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['钉钉插件','发行','账号','展示']

默认发布地址=[
    'https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli/releases/download',
    'https://gitee.com/dingtalk-real-ai/dingtalk-workspace-cli/releases/download',
]
默认超时=300000


@数据类(frozen=True)
class 钉钉配置:
    'dws 与技能目录，以及下载前缀'
    程序目录:str|None
    技能目录:str|None
    发布地址:tuple
    超时毫秒:int


def 校验配置(数据:object=None)->钉钉配置:
    if 数据 is None:
        数据={}
    if type(数据) is not dict:
        raise TypeError('dingtalk 配置必须是对象')
    目录=数据['binDir'] if 'binDir' in 数据 else None
    技能目录=数据['skillsDir'] if 'skillsDir' in 数据 else None
    地址=数据['releaseUrls'] if 'releaseUrls' in 数据 else list(默认发布地址)
    超时=数据['releaseTimeoutMs'] if 'releaseTimeoutMs' in 数据 else 默认超时
    if 目录 is not None and (not isinstance(目录,str) or len(目录.strip())==0):
        raise ValueError('dingtalk：binDir 不得为空')
    if 技能目录 is not None and (not isinstance(技能目录,str) or len(技能目录.strip())==0):
        raise ValueError('dingtalk：skillsDir 不得为空')
    if not isinstance(地址,list) or len(地址)==0:
        raise ValueError('dingtalk：releaseUrls 必须至少列出一个 URL')
    for 一项 in 地址:
        if not isinstance(一项,str) or not 一项.startswith('https://') or any(字符 in 一项 for 字符 in ' ?#@'):
            raise ValueError(f'releaseUrls: {一项} is not a URL')
    if not 是否整值数(超时) or 超时<=0 or 超时>定时器延迟上限毫秒:
        raise ValueError('dingtalk：releaseTimeoutMs 必须是正整数')
    return 钉钉配置(目录,技能目录,tuple(地址),int(超时))


class 钉钉插件:
    '登记 dws 账号与文件系统技能根，并触发准备'
    依赖=['cliAccounts','skills']
    Config=校验配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '配置校验后登记 dws 账号，并挂上技能根'
        上下文=自身.上下文
        部署=校验配置(自身.配置值)
        配置档=上下文.获取服务('profileContext',False) if hasattr(上下文,'获取服务') else None
        日志=上下文.日志 if hasattr(上下文,'日志') else None
        发行实例=dws发行({
            'binDir':部署.程序目录,
            'skillsDir':部署.技能目录,
            'releaseUrls':list(部署.发布地址),
            'releaseTimeoutMs':部署.超时毫秒,
            'profile':配置档,
        },日志)
        可执行=os.path.join(发行实例.目录,可执行文件名())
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
