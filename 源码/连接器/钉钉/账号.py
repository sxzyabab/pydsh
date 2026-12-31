'检查、登录与退出钉钉 dws 账号'
from __future__ import annotations
lazy import json,re
lazy from collections.abc import Callable as 可调用
lazy from ...连接器.命令行账号 import 运行选项
lazy from .展示 import 钉钉账号

__all__=['绑定执行']

授权链接=re.compile(r'^\s*(https://\S+)\s*$')
不确定=frozenset(['local_state_requires_repair','local_state_unreadable','ciphertext_key_mismatch','dek_missing','keychain_unavailable'])

def 解析状态(输出:str)->dict|None:
    try:
        值=json.loads(输出)
    except (TypeError,ValueError,json.JSONDecodeError):
        return None
    if type(值) is not dict or 'authenticated' not in 值 or type(值['authenticated']) is not bool:
        return None
    return 值

def 读账号(状态:dict)->钉钉账号:
    if not 状态['authenticated']:
        原因=状态['reason'] if 'reason' in 状态 else None
        return 钉钉账号('unverified' if 原因 in 不确定 else 'signed-out')
    用户名=状态['user_name'] if 'user_name' in 状态 and 状态['user_name'] else None
    组织名=状态['corp_name'] if 'corp_name' in 状态 and 状态['corp_name'] else None
    return 钉钉账号('connected',用户名,组织名)

def 读配置档(状态:dict)->str|None:
    if not 状态['authenticated']:
        return None
    组织=状态['corp_id'] if 'corp_id' in 状态 else None
    用户=状态['user_id'] if 'user_id' in 状态 else None
    if not 组织 or not 用户:
        return None
    return 组织+':'+用户

def 绑定执行(发行:object)->可调用:
    '返回绑定到 dws 安装的账号操作函数'
    当前配置档=None
    def 检查(控制:object)->钉钉账号:
        '还没安装时先下载，再按 auth status 发布账号'
        nonlocal 当前配置档
        if not 发行.已安装():
            控制.阶段('downloading')
            try:
                发行.安装()
            except Exception:
                控制.发布(钉钉账号('not-installed'))
                raise
            控制.阶段('checking')
        结果=控制.运行('auth-status',['auth','status','--format','json'])
        状态=解析状态(结果.标准输出) if 结果.退出码==0 else None
        if 状态 is None:
            raise RuntimeError('dingtalk：auth status 失败，或打印了无法识别的状态')
        账号=读账号(状态)
        当前配置档=读配置档(状态)
        控制.发布(账号)
        return 账号
    def 登录(控制:object):
        控制.阶段('authorizing')
        def 行(流:str,文本:str):
            if 流=='stderr':
                匹配=授权链接.match(文本)
                if 匹配 is not None:
                    控制.提供链接(匹配.group(1))
        结果=控制.运行('auth-login',['auth','login','--no-browser','--format','json'],运行选项(True,行))
        if 结果.退出码!=0:
            raise RuntimeError(f'dingtalk：auth login 退出码为 {结果.退出码}')
        控制.阶段('checking')
        if 检查(控制).状态!='connected':
            raise RuntimeError('dingtalk：auth login 之后没有已登录账号')
    def 退出(控制:object):
        if 当前配置档 is None:
            raise RuntimeError('dingtalk：没有可登出的已登录账号')
        控制.阶段('signing-out')
        结果=控制.运行('auth-logout',['auth','logout','--profile',当前配置档])
        if 结果.退出码!=0:
            raise RuntimeError(f'dingtalk：auth logout 退出码为 {结果.退出码}')
        检查(控制)
    def 执行(种类:str,控制:object):
        if 种类=='check':
            检查(控制)
            return
        if 种类=='sign-in':
            登录(控制)
            return
        if 种类=='sign-out':
            退出(控制)
            return
        raise ValueError(f'dingtalk: unknown operation {种类}')
    return 执行
