'飞书插件页展示与固定中文文案'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...连接器.命令行账号 import (
    页面操作,页面确认,页面按钮,页面注释,页面失败,展示块,
)
if 仅类型检查:
    from ...连接器.命令行账号 import 账号视图

__all__=['飞书包名','操作表','展示账号','飞书账号']

飞书包名='@deepseek-ai/dsh-feishu'
检查命令={'kind':'start','operation':'check'}
链接命令={'kind':'start','operation':'link-app'}
登录命令={'kind':'start','operation':'sign-in'}
退出命令={'kind':'start','operation':'sign-out'}

操作表=(
    页面操作('check'),
    页面操作('link-app','飞书应用已关联'),
    页面操作('sign-in','飞书已连接'),
    页面操作('sign-out','已退出飞书登录'),
)


@数据类(frozen=True)
class 飞书账号:
    'lark-cli 报告的账号状态'
    状态:str
    应用标识:str|None=None
    用户名:str|None=None


def 展示账号(视图:账号视图)->展示块:
    '按账号状态给出插件页区块'
    账号=视图.账号
    操作=视图.操作
    if 操作 is not None and 操作.种类=='check':
        return 展示块('checking','正在检查连接')
    if 操作 is not None:
        按钮=[]
        if 操作.授权网址:
            按钮.append(页面按钮('打开授权页面',{'kind':'open'},'primary'))
        if 操作.可取消:
            按钮.append(页面按钮('取消',{'kind':'cancel'},'ghost'))
        阶段=操作.阶段
        if 阶段=='configuring':
            状态,细节='正在配置应用','在打开的页面中创建或选择飞书应用。'
        elif 阶段=='authorizing':
            状态,细节='正在授权','在打开的页面中确认登录。'
        elif 阶段=='signing-out':
            状态,细节='正在退出登录',None
        else:
            状态,细节='正在连接',None
        return 展示块('connecting',状态,tuple(按钮),(),'连接中',细节)
    失败=None
    if 视图.结果 is not None and 视图.结果.结局=='failed':
        失败=页面失败('操作未完成，请重试')
    状态名=账号.状态
    if 状态名=='unchecked':
        return 展示块('checking','正在检查连接')
    if 状态名=='unconfigured':
        return 展示块(
            'disconnected','未连接',
            (页面按钮('关联应用',链接命令,'primary'),),(),'未连接',
            '先关联一个飞书应用，再登录。',链接命令,失败,
        )
    应用注=(页面注释(
        f'已关联应用 {账号.应用标识 or ""}',
        页面按钮(
            '更换应用',链接命令,'ghost',
            页面确认('更换飞书应用？','将替换当前应用配置与登录。','更换应用'),
        ),
    ),)
    if 状态名=='signed-out':
        return 展示块(
            'disconnected','未连接',
            (页面按钮('登录',登录命令,'primary'),),应用注,'未连接',
            '应用已关联，登录后即可在对话中使用。',登录命令,失败,
        )
    if 状态名=='unverified':
        return 展示块(
            'unavailable','暂时无法连接',
            (页面按钮('重试',检查命令),),应用注,'暂时无法连接',
            '账号状态异常，请重试检查。',None,失败,
        )
    if 状态名=='connected':
        名=账号.用户名
        return 展示块(
            'connected','已连接',
            (页面按钮(
                '退出登录',退出命令,None,
                页面确认('退出飞书登录？','退出后对话中无法使用飞书，直到再次登录。','退出登录'),
            ),),
            应用注,'已连接',
            f'已登录为 {名}' if 名 else '可以在对话中直接请 Agent 使用飞书。',
            None,失败,
        )
    raise ValueError(f'feishu: unknown account state {状态名}')
