'钉钉插件页展示与固定中文文案'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...连接器.命令行账号 import (
    页面操作,页面确认,页面按钮,页面失败,展示块,
)
if 仅类型检查:
    from ...连接器.命令行账号 import 账号视图

__all__=['钉钉包名','操作表','展示账号','钉钉账号']

钉钉包名='@deepseek-ai/dsh-dingtalk'
检查命令={'kind':'start','operation':'check'}
登录命令={'kind':'start','operation':'sign-in'}
退出命令={'kind':'start','operation':'sign-out'}

操作表=(
    页面操作('check'),
    页面操作('sign-in','钉钉已连接'),
    页面操作('sign-out','已退出钉钉登录'),
)


@数据类(frozen=True)
class 钉钉账号:
    'dws 报告的账号状态'
    状态:str
    用户名:str|None=None
    组织名:str|None=None


def 已连接细节(账号:钉钉账号)->str:
    名=账号.用户名
    组织=账号.组织名
    if 名 is None:
        return '可以在对话中直接请 Agent 使用钉钉。'
    if 组织 is None:
        return f'已登录为 {名}。可以在对话中直接请 Agent 使用钉钉。'
    return f'已登录为 {组织} 的 {名}。可以在对话中直接请 Agent 使用钉钉。'


def 展示账号(视图:账号视图)->展示块:
    '按 dws 账号状态给出插件页区块'
    账号=视图.账号
    操作=视图.操作
    if 操作 is not None and 操作.种类=='check':
        下载中=操作.阶段=='downloading'
        按钮=()
        if 操作.可取消:
            按钮=(页面按钮('取消',{'kind':'cancel'},'ghost'),)
        return 展示块(
            'checking','正在下载 dws 及其技能' if 下载中 else '正在检查连接',按钮,(),
        )
    if 操作 is not None:
        if 操作.种类=='sign-out':
            状态文='正在退出登录'
        elif 操作.阶段=='authorizing':
            状态文='等待在钉钉页面授权'
        else:
            状态文='正在连接'
        授权中=状态文=='等待在钉钉页面授权' and 操作.授权网址
        按钮=[]
        if 授权中:
            按钮.append(页面按钮('打开授权页面',{'kind':'open'},'primary'))
        if 操作.可取消:
            按钮.append(页面按钮('取消',{'kind':'cancel'},'ghost'))
        详情=None
        if 授权中:
            详情='在打开的钉钉页面中扫码确认，完成后回到这里查看结果。页面没有打开时，点击“打开授权页面”。'
        return 展示块('connecting',状态文,tuple(按钮),(),'连接中',详情)
    失败=None
    if 视图.结果 is not None and 视图.结果.结局=='failed':
        文='登录未完成，请重试。如果组织还没有开启 CLI 访问，请联系组织管理员开启，或在授权页申请。' if 视图.结果.种类=='sign-in' else '操作未完成，请重试'
        失败=页面失败(文)
    def 不可用(缺失:bool)->展示块:
        return 展示块(
            'unavailable','暂时无法确认登录状态',
            (页面按钮('重试',检查命令),),(),'待确认',
            '没能下载 dws 或它的技能，请检查网络或代理后重试。' if 缺失 else '已保留现有登录，可以稍后重试。',
            None,失败,
        )
    状态名=账号.状态
    if 状态名=='unchecked':
        return 不可用(False) if 失败 is not None else 展示块('checking','正在检查连接')
    if 状态名=='not-installed':
        return 不可用(True)
    if 状态名=='unverified':
        return 不可用(False)
    if 状态名=='signed-out':
        return 展示块(
            'disconnected','未连接',
            (页面按钮('连接钉钉',登录命令,'primary'),),(),'未连接',
            '登录已加入组织的钉钉账号后，就可以在对话中使用日程、待办、文档、AI 表格、群聊和通讯录等功能。组织管理员需要先在钉钉开发者后台开启 CLI 访问；未开启时，可以在授权页向管理员申请。',
            登录命令,失败,
        )
    if 状态名=='connected':
        return 展示块(
            'connected','已连接',
            (
                页面按钮('登录其他组织',登录命令),
                页面按钮(
                    '退出登录',退出命令,None,
                    页面确认(
                        '退出钉钉登录？',
                        '将退出当前钉钉账号，这台电脑终端里的 dws 也会退出这个账号；本机登录的其他组织账号不受影响。',
                        '退出登录',
                    ),
                ),
            ),
            (),'已连接',已连接细节(账号),None,失败,
        )
    raise ValueError(f'dingtalk: unknown account state {状态名}')
