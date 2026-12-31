'企业微信插件页展示与固定中文文案'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...连接器.命令行账号 import (
    页面操作,页面确认,页面按钮,页面注释,页面失败,展示块,
)
if 仅类型检查:
    from ...连接器.命令行账号 import 账号视图

__all__=['企业微信包名','操作表','展示账号','企业微信账号']

企业微信包名='@deepseek-ai/dsh-wecom'
检查命令={'kind':'start','operation':'check'}
连接命令={'kind':'start','operation':'connect'}

操作表=(
    页面操作('check'),
    页面操作('connect','企业微信已授权'),
)


@数据类(frozen=True)
class 企业微信账号:
    'wecom-cli 报告的授权与技能状态'
    状态:str
    技能:str
    机器人标识:str|None=None


def 技能注释(技能:str)->tuple:
    if 技能=='installed':
        return ()
    if 技能=='downloading':
        return (页面注释('正在从 GitHub 下载企业微信技能，下载完成后即可在对话中使用。'),)
    if 技能=='failed':
        return (页面注释(
            '企业微信技能没能下载，Agent 暂时用不了企业微信的子指南。请确认这台电脑能访问 GitHub，然后重试。',
            页面按钮('重试',检查命令),
        ),)
    raise ValueError(f'wecom: unknown skills state {技能}')


def 展示账号(视图:账号视图)->展示块:
    '按授权与技能下载状态给出插件页区块'
    注释=技能注释(视图.账号.技能)
    操作=视图.操作
    if 操作 is not None and 操作.种类=='check':
        return 展示块('checking','正在检查授权',(),注释)
    if 操作 is not None:
        按钮=[]
        if 操作.授权网址:
            按钮.append(页面按钮('打开扫码页面',{'kind':'open'},'primary'))
        if 操作.可取消:
            按钮.append(页面按钮('取消',{'kind':'cancel'},'ghost'))
        详情=None
        if 操作.授权网址:
            详情='在打开的页面中用企业微信扫码并确认，完成后回到这里查看结果。页面没有打开时，点击“打开扫码页面”。'
        return 展示块(
            'connecting',
            '等待扫码授权' if 操作.阶段=='authorizing' else '正在确认授权',
            tuple(按钮),注释,'授权中',详情,
        )
    失败=None
    if 视图.结果 is not None and 视图.结果.结局=='failed':
        失败=页面失败('操作未完成，请重试')
    状态名=视图.账号.状态
    if 状态名=='unchecked':
        if 失败 is None:
            return 展示块('checking','正在检查授权',(),注释)
        return 展示块(
            'unavailable','暂时无法读取授权状态',
            (页面按钮('重试',检查命令),),注释,'待确认',
            '没能读取 wecom-cli 的授权状态，可以稍后重试。',None,失败,
        )
    if 状态名=='unauthorized':
        return 展示块(
            'disconnected','未授权',
            (页面按钮('连接企业微信',连接命令,'primary'),),注释,'未授权',
            '用企业微信扫码绑定一个智能机器人。授权后，可以在对话中通过这个机器人使用企业微信的文档、日程、会议、待办和消息等功能。',
            连接命令,失败,
        )
    if 状态名=='authorized':
        注=list(注释)
        if 视图.账号.机器人标识 is not None:
            注= [页面注释(f'已绑定机器人：{视图.账号.机器人标识}'),*注]
        return 展示块(
            'connected','已授权',
            (页面按钮(
                '更换机器人',连接命令,None,
                页面确认(
                    '更换机器人？',
                    '将重新扫码绑定一个智能机器人，替换这台电脑上 wecom-cli 当前绑定的机器人，终端里的 wecom-cli 也一起更换。',
                    '更换机器人',
                ),
            ),),
            tuple(注),'已授权',
            '可以在对话中直接请 Agent 使用企业微信。',None,失败,
        )
    raise ValueError(f'wecom: unknown account state {状态名}')
