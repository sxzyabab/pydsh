'腾讯会议插件页展示与固定中文文案'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...连接器.命令行账号 import (
    页面操作,页面确认,页面按钮,页面注释,页面失败,展示块,
)
if 仅类型检查:
    from ...连接器.命令行账号 import 账号视图

__all__=['腾讯会议包名','操作表','展示账号','腾讯会议账号']

腾讯会议包名='@deepseek-ai/dsh-tencent-meeting'
检查命令={'kind':'start','operation':'check'}
登录命令={'kind':'start','operation':'sign-in'}
退出命令={'kind':'start','operation':'sign-out'}

操作表=(
    页面操作('check'),
    页面操作('sign-in','腾讯会议已连接'),
    页面操作('sign-out','已退出腾讯会议登录'),
)


@数据类(frozen=True)
class 腾讯会议账号:
    'tmeet 报告的账号与技能状态'
    状态:str
    技能:str
    用户名:str|None=None


def 技能注释(技能:str)->tuple:
    if 技能=='installed':
        return ()
    if 技能=='downloading':
        return (页面注释('正在从 GitHub 下载腾讯会议技能，下载完成后即可在对话中使用。'),)
    if 技能=='failed':
        return (页面注释(
            '腾讯会议技能没能下载，Agent 暂时用不了腾讯会议的子指南。请确认这台电脑能访问 GitHub，然后重试。',
            页面按钮('重试',检查命令),
        ),)
    raise ValueError(f'tencent-meeting: unknown skills state {技能}')


def 展示账号(视图:账号视图)->展示块:
    '按账号与技能下载状态给出插件页区块'
    注释=技能注释(视图.账号.技能)
    操作=视图.操作
    if 操作 is not None and 操作.种类=='check':
        return 展示块('checking','正在检查连接',(),注释)
    if 操作 is not None:
        阶段=操作.阶段
        if 操作.种类=='sign-out':
            状态文='正在退出登录'
        elif 阶段=='authorizing':
            状态文='等待在腾讯会议页面授权'
        else:
            状态文='正在连接'
        授权中=状态文=='等待在腾讯会议页面授权' and 操作.授权网址
        按钮=[]
        if 授权中:
            按钮.append(页面按钮('打开腾讯会议页面',{'kind':'open'},'primary'))
        if 操作.可取消:
            按钮.append(页面按钮('取消',{'kind':'cancel'},'ghost'))
        详情=None
        if 授权中:
            详情='在打开的腾讯会议页面中确认授权，完成后回到这里查看结果。页面没有打开时，点击“打开腾讯会议页面”。'
        return 展示块('connecting',状态文,tuple(按钮),注释,'连接中',详情)
    失败=None
    if 视图.结果 is not None and 视图.结果.结局=='failed':
        失败=页面失败('操作未完成，请重试')
    不可用=展示块(
        'unavailable','暂时无法确认登录状态',
        (页面按钮('重试',检查命令),),注释,'待确认',
        '已保留现有登录，可以稍后重试。',None,失败,
    )
    状态名=视图.账号.状态
    if 状态名=='unchecked':
        return 不可用 if 失败 is not None else 展示块('checking','正在检查连接',(),注释)
    if 状态名=='unverified':
        return 不可用
    if 状态名=='signed-out':
        return 展示块(
            'disconnected','未连接',
            (页面按钮('连接腾讯会议',登录命令,'primary'),),注释,'未连接',
            '登录腾讯会议账号后，就可以在对话中使用会议、录制、纪要和会议报告等功能。',
            登录命令,失败,
        )
    if 状态名=='connected':
        名=视图.账号.用户名 or ''
        return 展示块(
            'connected','已连接',
            (页面按钮(
                '退出登录',退出命令,None,
                页面确认('退出腾讯会议登录？','将退出 tmeet 的登录，这台电脑终端里的 tmeet 也会一起退出。','退出登录'),
            ),),
            注释,'已连接',
            f'已登录为 {名}。可以在对话中直接请 Agent 使用腾讯会议。',
            None,失败,
        )
    raise ValueError(f'tencent-meeting: unknown account state {状态名}')
