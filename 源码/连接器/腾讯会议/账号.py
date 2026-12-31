'检查、登录与退出腾讯会议 CLI 默认账号'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from ...连接器.命令行账号 import 运行选项
lazy from .展示 import 腾讯会议账号

__all__=['绑定执行']

登录链接=re.compile(r'^authorize url: (https://\S+)[ \t]*$')
未登录=re.compile(r'^[ \t]*(?:Not logged in|Session has expired)\.',re.M)
已登录=re.compile(r'^Logged in$',re.M)
刷新过期=re.compile(r'^[ \t]*RefreshToken:[ \t]+expired\b',re.M)
用户名行=re.compile(r'^[ \t]*UserName:[ \t]+(\S.*?)[ \t]*$',re.M)

def 读状态(输出:str,技能:str)->腾讯会议账号|None:
    if 未登录.search(输出):
        return 腾讯会议账号('signed-out',技能)
    if not 已登录.search(输出):
        return None
    if 刷新过期.search(输出):
        return 腾讯会议账号('signed-out',技能)
    匹配=用户名行.search(输出)
    if 匹配 is None:
        return 腾讯会议账号('unverified',技能)
    return 腾讯会议账号('connected',技能,匹配.group(1))

class 腾讯会议账号工具:
    '腾讯会议 CLI 的登录状态检查'

    @staticmethod
    def 检查(指南:object,控制:object)->腾讯会议账号:
        '向 CLI 查询登录状态并发布账号'
        指南.重试()
        结果=控制.运行('auth-status',['auth','status'])
        登录=读状态(结果.标准输出,指南.状态()) if 结果.退出码==0 else None
        if 登录 is None:
            raise RuntimeError('tencent-meeting：auth status 失败，或打印了无法识别的状态')
        控制.发布(登录)
        return 登录

def 登录(指南:object,控制:object):
    控制.阶段('authorizing')
    def 行(流:str,文本:str):
        if 流=='stdout':
            匹配=登录链接.match(文本)
            if 匹配 is not None:
                控制.提供链接(匹配.group(1))
    结果=控制.运行('auth-login',['auth','login','--no-browser'],运行选项(True,行))
    if 结果.退出码!=0:
        raise RuntimeError(f'tencent-meeting：auth login 退出码为 {结果.退出码}')
    控制.阶段('checking')
    if 腾讯会议账号工具.检查(指南,控制).状态!='connected':
        raise RuntimeError('tencent-meeting：auth login 之后没有通过核验的登录')

def 退出(指南:object,控制:object):
    控制.阶段('signing-out')
    结果=控制.运行('auth-logout',['auth','logout'])
    if 结果.退出码!=0:
        raise RuntimeError(f'tencent-meeting：auth logout 退出码为 {结果.退出码}')
    腾讯会议账号工具.检查(指南,控制)

def 绑定执行(指南:object)->可调用:
    '返回按指南状态执行账号操作的函数'
    def 执行(种类:str,控制:object):
        if 种类=='check':
            腾讯会议账号工具.检查(指南,控制)
            return
        if 种类=='sign-in':
            登录(指南,控制)
            return
        if 种类=='sign-out':
            退出(指南,控制)
            return
        raise ValueError(f'tencent-meeting: unknown operation {种类}')
    return 执行
