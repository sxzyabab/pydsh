'桌面壳的私有凭据校验器。凭据只走父进程与宿主之间，从不进浏览器 cookie'
from __future__ import annotations
lazy import hmac
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .异常 import 认证错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','桌面认证插件','桌面认证','认证错误']

包名='@deepseek-ai/dsh-host-authentication-desktop'

凭据cookie名='dsh-desktop-session'#桌面壳写在 cookie 里的会话名

@数据类(frozen=True)
class 所有者主体:
    '桌面认证通过后的主体'
    种类:str='owner'


class 桌面认证(服务):
    '记住桌面壳给的那份凭据，并按 cookie 校验'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '读一次凭据。配置必须给出 readSecret'
        super().__init__(上下文,'connectionAuthenticationDesktop')
        读取凭据=配置值['readSecret'] if 配置值 is not None and 'readSecret' in 配置值 else None
        if 读取凭据 is None:
            raise 认证错误('桌面认证配置必须给出 readSecret')
        自身._期望=读取凭据().encode('ascii')

    def 认证(自身,头表:dict)->所有者主体|None:
        '校验桌面会话 cookie。返回所有者对象或 None'
        cookie值=None
        原cookie=头表.get('cookie')
        if not isinstance(原cookie,str):
            return None
        for 段 in 原cookie.split(';'):
            等号=段.find('=')
            if 等号<0 or 段[:等号].strip()!=凭据cookie名:
                continue
            if cookie值 is not None:
                return None#同一个名字出现两次，拒绝
            cookie值=段[等号+1:].strip()
        #无填充 base64url 的 32 字节是 43 个字符
        if cookie值 is None or len(cookie值)!=43:
            return None
        if not all(字符.isalnum() or 字符 in '-_' for 字符 in cookie值):
            return None
        实际=cookie值.encode('ascii')
        if len(实际)!=len(自身._期望):
            return None
        if not hmac.compare_digest(实际,自身._期望):
            return None
        return 所有者主体()


class 认证_桌面插件:
    '挂上桌面认证服务'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        服务实例=桌面认证(上下文,配置值)
        上下文.提供服务('connectionAuthenticationDesktop',服务实例)

default=认证_桌面插件
