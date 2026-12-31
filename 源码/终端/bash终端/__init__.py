'登记持久 shell PTY 后端：叠在子进程终端原语上，配合共享沙盒策略、有界输出与提供方拥有的会话清理'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from ...基础设施.通用工具 import 存在内部键,设置内部数据
lazy from ...沙盒.沙盒策略 import 政策解析请求
lazy from ...子进程.子进程 import 终端启动规格,进程环境
lazy from ..终端 import 终端后端清理错误
lazy from . import (
    异常,
    会话,
    清洗,
    配置,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..终端 import 后端搭建规格
    from .配置 import 终端bash配置

__all__=['bash终端插件','Bash终端后端']

def 确保沙盒模式栅栏(上下文:上下文,所有者:object):
    '有活动 PTY 时禁止改沙盒模式'
    if 存在内部键(所有者,'bash终端.沙盒模式栅栏'):
        return
    设置内部数据(所有者,'bash终端.沙盒模式栅栏',True)
    终端=上下文.terminals
    沙盒策略=上下文.sandboxPolicy
    会话投影=上下文.sessionProjections
    def 内部派发(_模式:object,事件名:str,参数:object,*其余:object):
        '拦截 session/event 上的 sandbox/mode'
        if 事件名!='session/event':
            return
        目标会话=参数[0]
        事件=参数[1]
        if 目标会话 is not 所有者.session or 事件.类型!='sandbox/mode':
            return
        折叠=会话投影.状态(目标会话,'sandboxMode')
        当前模式=沙盒策略.默认模式 if 折叠 is None else 折叠
        事件数据=事件.数据
        新模式=事件数据['mode'] if 事件数据 is not None and 'mode' in 事件数据 else None
        if 新模式==当前模式 or not 终端.有所有者活动(所有者):
            return
        raise 异常.终端bash错误(f'持久终端还开着或正在创建，不能把沙盒模式从「{当前模式}」改成「{新模式}」。请等创建结束并先关闭这些会话')
    所有者.ctx.监听('internal/dispatch',内部派发,{'全局':True})

class Bash终端后端:
    '以配置的类型注册的本地 shell 后端'
    def __init__(自身,上下文:上下文,配置值:终端bash配置,搭建终端:可调用|None=None,创建会话:可调用|None=None):
        '注入上下文、配置与可替换的搭建钩子'
        自身.上下文=上下文
        自身.配置=配置值
        自身.type=配置值.后端类型
        自身.搭建终端=搭建终端
        自身.创建会话=创建会话

    def 搭建(自身,规格:后端搭建规格)->object:
        '拉起终端，创建会话，等到首个提示符。失败则先关闭再抛出'
        所有者=规格.所有者
        确保沙盒模式栅栏(自身.上下文,所有者)
        政策=自身.上下文.sandboxPolicy.解析(政策解析请求(所有者.session))
        参数表=[自身.配置.命令解释器路径,*list(自身.配置.命令解释器参数)]
        #不是 danger-full-access 时，用 sandbox 改写启动参数
        if 政策.模式!='danger-full-access':
            沙箱=自身.上下文.获取服务('sandbox',False)
            if 沙箱 is None:
                raise 异常.终端bash错误(f'terminal-bash：沙盒模式「{政策.模式}」需要执行环境里的 sandbox')
            参数表=list(沙箱.隔离(参数表,政策).参数表)
        if len(参数表)==0 or 参数表[0] is None:
            raise 异常.终端bash错误('terminal-bash：沙盒返回了空的启动参数')
        工作目录=规格.工作目录
        if 工作目录 is None:
            工作目录=自身.上下文.workingDirectory.确保目录(所有者)
        终端规格=终端启动规格(
            tuple(参数表),
            工作目录,
            自身.配置.行数,
            自身.配置.列数,
            'dumb',
            自身.配置.拆除宽限毫秒,
            进程环境((
                ('TERM','dumb'),
                ('PAGER','cat'),
                ('GIT_PAGER','cat'),
                ('PS1',清洗.受控提示符),
                ('PROMPT_COMMAND','printf "\\033]133;D;%s\\007" "$?"; PS1=\''+清洗.受控提示符+'\''),
                ('BASH_SILENCE_DEPRECATION_WARNING','1'),
                ('DSH_SHELL','1'),
                ('DSH_SESSION_ID',所有者.id),
                ('DSH_PTY_SESSION_ID',规格.会话标识),
            )),
        )
        if 自身.搭建终端 is None:
            终端句柄=自身.上下文.subprocess.启动终端(终端规格)
        else:
            终端句柄=自身.搭建终端(终端规格)
        if 自身.创建会话 is None:
            pty会话=会话.本地PTY会话(终端句柄,自身.配置)
        else:
            pty会话=自身.创建会话(终端句柄,自身.配置)
        try:
            pty会话.初始化()
        except BaseException as 错误:
            #启动失败先关闭；关闭也失败则同时带上两个错误
            try:
                pty会话.关闭('PTY 启动失败')
            except BaseException as 关闭错误:
                raise 终端后端清理错误(错误,关闭错误) from 错误
            raise
        return pty会话#已就绪的会话

class bash终端插件:
    '注册本地 PTY 后端'
    依赖=['terminals','sandboxPolicy','sessionProjections','subprocess','workingDirectory']
    Config=配置.终端bash配置

    def __init__(自身,上下文:上下文,配置值:配置.终端bash配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记后端'
        上下文=自身.上下文
        上下文.terminals.登记后端(Bash终端后端(上下文,自身.配置值))

default=bash终端插件
