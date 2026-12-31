'检查与扫码绑定企业微信 CLI 机器人'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from ...连接器.命令行账号 import 运行选项
lazy from .展示 import 企业微信账号

__all__=['绑定执行']

授权链接=re.compile(r'^\s*(https://\S+)\s*$')
状态行=re.compile(r'^Status:[ \t]*(authorized|unauthorized)[ \t]*$',re.M)
机器人行=re.compile(r'^Bot ID:[ \t]*(\S+)[ \t]*$',re.M)

class 企业微信账号工具:
    '企业微信 CLI 的授权状态检查'

    @staticmethod
    def 检查(指南:object,控制:object)->企业微信账号:
        '向 CLI 查询授权状态并发布账号'
        指南.重试()
        结果=控制.运行('auth-status',['auth','show'])
        匹配状态=状态行.search(结果.标准输出)
        状态=匹配状态.group(1) if 匹配状态 is not None else None
        if 结果.退出码!=0 or 状态 not in ('authorized','unauthorized'):
            raise RuntimeError('wecom：auth show 失败，或打印了无法识别的状态')
        机器人=None
        if 状态=='authorized':
            匹配=机器人行.search(结果.标准输出)
            if 匹配 is not None:
                机器人=匹配.group(1)
        账号=企业微信账号(状态,指南.状态(),机器人)
        控制.发布(账号)
        return 账号

def 连接(指南:object,控制:object):
    控制.阶段('authorizing')
    def 行(流:str,文本:str):
        if 流=='stdout':
            匹配=授权链接.match(文本)
            if 匹配 is not None:
                控制.提供链接(匹配.group(1))
    初始化=控制.运行('auth-init',['auth','init','--noninteractive','--no-browser'],运行选项(True,行))
    if 初始化.退出码!=0:
        raise RuntimeError(f'wecom：auth init 退出码为 {初始化.退出码}')
    控制.阶段('checking')
    if 企业微信账号工具.检查(指南,控制).状态!='authorized':
        raise RuntimeError('wecom：auth init 之后没有授权')

def 绑定执行(指南:object)->可调用:
    '返回按指南状态执行账号操作的函数'
    def 执行(种类:str,控制:object):
        if 种类=='check':
            企业微信账号工具.检查(指南,控制)
            return
        if 种类=='connect':
            连接(指南,控制)
            return
        raise ValueError(f'wecom: unknown operation {种类}')
    return 执行
