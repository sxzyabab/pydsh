'登记腾讯会议 CLI 账号与上游入口技能'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...连接器.命令行账号 import 账号登记,命令行描述
from ...连接器.上游技能 import 上游技能登记
from .目录 import 程序名,解析可执行
from .账号 import 绑定执行
from .展示 import 腾讯会议包名,操作表,展示账号,腾讯会议账号
from .技能 import 入口路径,腾讯会议技能集
from . import 目录,账号,展示,技能
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['腾讯会议插件','目录','账号','展示','技能']


@数据类(frozen=True)
class 腾讯会议配置:
    'tmeet 与上游指南目录'
    程序目录:str|None
    技能目录:str|None


def 校验配置(数据:object=None)->腾讯会议配置:
    if 数据 is None:
        数据={}
    if type(数据) is not dict:
        raise TypeError('tencent-meeting 配置必须是对象')
    目录值=数据['binDir'] if 'binDir' in 数据 else None
    技能目录=数据['skillsDir'] if 'skillsDir' in 数据 else None
    if 目录值 is not None and (not isinstance(目录值,str) or len(目录值.strip())==0):
        raise ValueError('tencent-meeting：binDir 不得为空')
    if 技能目录 is not None and (not isinstance(技能目录,str) or len(技能目录.strip())==0):
        raise ValueError('tencent-meeting：skillsDir 不得为空')
    return 腾讯会议配置(目录值,技能目录)


class 腾讯会议插件:
    '登记入口技能与 CLI 账号'
    依赖=['cliAccounts','upstreamSkills']
    Config=校验配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记上游指南和 CLI 账号，技能状态变化时再发布'
        上下文=自身.上下文
        部署=校验配置(自身.配置值)
        可执行路径=解析可执行(部署.程序目录)
        指南=上下文.upstreamSkills.登记(上游技能登记(
            'tencent-meeting',入口路径,腾讯会议技能集,部署.技能目录,
        ))
        句柄=上下文.cliAccounts.登记(账号登记(
            'tencent-meeting',腾讯会议包名,
            命令行描述('Tencent Meeting',程序名,可执行路径),
            腾讯会议账号('unchecked',指南.状态()),
            'check',('authorizing',),('meeting.tencent.com',),
            绑定执行(指南),操作表,展示账号,
        ))
        def 装()->object:
            def 同步(状态:object):
                账号=句柄.快照().账号
                句柄.发布(腾讯会议账号(账号.状态,状态,账号.用户名))
            return 指南.观察(同步)
        上下文.副作用(装,'tencent-meeting: guide')

default=腾讯会议插件
