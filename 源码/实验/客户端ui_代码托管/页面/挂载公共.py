'挂载共用的依赖名、页签标识和远程结果读取'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..宿主.本地差异 import 差异过大,没有分叉点,过滤器配置错误
lazy from ..宿主.面板控制器 import 工作树已开始,动作头已变
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[]


def 页面失败码(错误:object)->object:
    '页面认得的失败码。只在包装成 error 字典时写出，进程内按类型分'
    if isinstance(错误,差异过大):
        return 'forgePanel/diff-too-large'
    if isinstance(错误,没有分叉点):
        return 'forgePanel/no-fork-point'
    if isinstance(错误,过滤器配置错误):
        return 'forgePanel/filter-config-failed'
    if isinstance(错误,工作树已开始):
        return 'forgePanel/session-started'
    if isinstance(错误,动作头已变):
        return 'forgePanel/stale-head'
    return getattr(错误,'code',None)

页签标识='@deepseek-ai/dsh-experimental-client-ui-forge'
页签种类='forge-panel'


def 获取会话(上下文:上下文,会话标识:str)->object:
    '把会话标识解析成这一棵树上的会话'
    结果=上下文.sessionController.解析智能体(会话标识)
    if isinstance(结果,dict) and 'agent' in 结果:
        return 结果['agent'].session
    if isinstance(结果,dict) and 'error' in 结果:
        raise 结果['error']
    raise RuntimeError('forge-panel: Session '+str(会话标识)+' is not retained')


def 包装调用(动作:可调用)->object:
    '直接调用失败时收成页面原来认得的错误'
    try:
        return 动作()
    except Exception as 错误:
        return {
            'ok':False,
            'error':{'code':页面失败码(错误),'message':str(错误)},
            '异常':错误,
        }


def 读取远程值(结果:object)->object:
    '成功时取出值。回复是包装时失败则 None'
    if isinstance(结果,dict) and 结果.get('ok') is True:
        return 结果.get('value')
    if isinstance(结果,dict) and 结果.get('ok') is False:
        return None
    return 结果


def 读取远程失败(结果:object)->dict|None:
    '包装失败的 code 和 message。成功或裸值则 None'
    if isinstance(结果,dict) and 结果.get('ok') is False:
        错误=结果.get('error') or {}
        return {'code':错误.get('code'),'message':错误.get('message') or ''}
    return None


def 打开链接(窗口:object,网址:str):
    '在新浏览上下文打开，不把本页交给它'
    窗口.open(网址,'_blank','noopener,noreferrer')
